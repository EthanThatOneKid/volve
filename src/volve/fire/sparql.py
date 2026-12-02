"""Translate FIRE patterns to SPARQL WHERE + FILTER, and run them with rdflib.

SPARQL finds the matches. Selection, grouping, DISTINCT, ordering and limits are then
applied by the same code the in-memory executor uses (:mod:`volve.fire.project`).

``edges="reified"`` (the default) matches the ``rdf:Statement`` form written by
:func:`volve.fire.rdf.to_rdf` and has exact property-graph semantics. ``edges="plain"``
matches ordinary triples, for RDF that was not written by Volve; it cannot see edge
properties or tell parallel edges apart.

Translator notes, each there to keep results equal to the in-memory executor:

* Every comparison is guarded by a type test. rdflib orders values of unrelated types
  (``true < 2``), where FIRE says the result is unknown.
* ``IF(guard, x, 1/0)`` produces SPARQL's error value, which is FIRE's "unknown".
* AND is written with OR and NOT, because rdflib mishandles errors under ``&&``.
* A later OPTIONAL that continues from a variable of an earlier one checks a marker,
  because SPARQL would otherwise bind the still-unbound variable to anything.
* String constants are escaped by :func:`_string`: rdflib expands backslash-u escapes anywhere in
  the query text, even inside a string, and turns raw tabs into spaces.
* rdflib multiplies and divides in ``Decimal`` unless the right operand is a double, so
  operands are cast or rearranged until floating-point maths is done in floating point.
"""

from __future__ import annotations

from dataclasses import dataclass

import rdflib
from rdflib import Literal
from rdflib.namespace import RDF, XSD

from . import values
from .expr import (AllOf, AnyOf, Arithmetic, Comparison, Condition, Exists, Expr, IsBound, Membership, Negation,
                   Opaque, PropertyRef, Untranslatable, Variable)
from .graph import Edge, Graph, freeze_properties
from .pattern import Hop, Pattern, Rel, split_conditions
from .project import project
from .rdf import NODE, Vocabulary, read_edge_properties, read_node

_ERROR = "1/0"
_NO_DATATYPE = "<urn:volve:meta:noDatatype>"  # never equal to any literal's datatype
_DATATYPE_OF = {"boolean": XSD.boolean, "string": XSD.string, "date": XSD.date, "datetime": XSD.dateTime}
_EDGE_MODES = ("reified", "plain")
# A backslash is written as two codepoint escapes. Those expand to two backslashes before
# parsing, and the expansion is not scanned again, so a following "u0041" stays literal text.
_STRING_ESCAPES = str.maketrans({
    "\\": "\\u005C\\u005C", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t",
})


@dataclass(frozen=True)
class SparqlQuery:
    """SPARQL text with the mapping back to pattern variables."""
    text: str
    columns: tuple  # (pattern variable, SPARQL variable name)
    plain_edges: tuple  # (Rel, subject name, object name, reversed-flag name or None), plain mode only

    def __str__(self) -> str:
        return self.text


def _kind(term: str) -> str:
    """The FIRE kind of a value. An unbound or failed term makes this an error.

    ``isNumeric`` alone is not enough: rdflib returns false for an unbound variable,
    and ``datatype`` is what raises.
    """
    return f'IF(isNumeric({term}), "number", STR(datatype({term})))'


def _string(value: str) -> str:
    """A string constant that reaches the evaluator unchanged."""
    return f'"{value.translate(_STRING_ESCAPES)}"'


def _chain(condition: Condition, junction: type) -> list:
    """The operands of nested ANDs (or ORs) as one flat list."""
    if isinstance(condition, junction):
        return _chain(condition._left, junction) + _chain(condition._right, junction)
    return [condition]


def _only_reads(condition: Condition, variable: Variable) -> bool:
    """True for a simple test that reads this variable's properties and nothing else."""
    if not isinstance(condition, (Comparison, Membership)):
        return False
    sides = [getattr(condition, a, None) for a in ("left", "right", "expr")]
    refs = [side for side in sides if isinstance(side, Expr)]
    return bool(refs) and all(isinstance(r, PropertyRef) and r.variable is variable for r in refs)


def _indent(lines: list) -> list:
    return ["  " + line for line in lines]


def _connected(hops: tuple, bound: set) -> list:
    """Order hops so each one shares a variable with something earlier, where possible."""
    remaining, seen, ordered = list(hops), set(bound), []
    while remaining:
        index = next((i for i, h in enumerate(remaining) if h.source in seen or h.target in seen), 0)
        hop = remaining.pop(index)
        seen |= {hop.source, hop.target}
        ordered.append(hop)
    return ordered


class _Translator:
    def __init__(self, pattern: Pattern, vocabulary: Vocabulary, edges: str) -> None:
        if edges not in _EDGE_MODES:
            raise ValueError(f"edges must be one of {_EDGE_MODES}, got {edges!r}")
        self.pattern, self.vocabulary, self.reified = pattern, vocabulary, edges == "reified"
        self.names: dict = {}
        self.properties: dict = {}  # variable -> {property name: SPARQL variable}
        self.edge_ends: dict = {}  # Rel -> (source variable, target variable, reversed-flag or None)

    # --- names ----------------------------------------------------------------------------

    def name(self, variable: Variable) -> str:
        if variable not in self.names:
            prefix = "r" if isinstance(variable, Rel) else "n"
            self.names[variable] = f"?{prefix}{len(self.names)}"
        return self.names[variable]

    def property(self, ref: PropertyRef) -> str:
        known = self.properties.setdefault(ref.variable, {})
        if ref.name not in known:
            known[ref.name] = f"?p{sum(len(p) for p in self.properties.values())}"
        return known[ref.name]

    def collect_properties(self, condition: Condition) -> None:
        """Find every property any condition reads, before emitting the scopes."""
        if isinstance(condition, (AllOf, AnyOf)):
            self.collect_properties(condition._left)
            self.collect_properties(condition._right)
        elif isinstance(condition, Negation):
            self.collect_properties(condition._inner)
        elif isinstance(condition, Exists):
            for inner in condition.pattern.conditions:
                self.collect_properties(inner)
        else:
            pending = [getattr(condition, a, None) for a in ("left", "right", "expr")]
            while pending:
                side = pending.pop()
                if not self.reified and isinstance(side, Expr) and not isinstance(side, Arithmetic):
                    if any(isinstance(v, Rel) for v in side.variables()):
                        raise Untranslatable("conditions on an edge or its properties need edges='reified'")
                if isinstance(side, Arithmetic):
                    pending += [side.left, side.right]
                elif isinstance(side, PropertyRef):
                    self.property(side)

    # --- scopes ---------------------------------------------------------------------------

    def hop(self, hop: Hop) -> tuple:
        """Return (graph patterns, filters that belong to the enclosing scope)."""
        source, target = self.name(hop.source), self.name(hop.target)
        predicate = self.vocabulary.relation_iri(hop.rel._type).n3()
        if self.reified:
            edge = self.name(hop.rel)

            def oriented(a, b):
                # rdflib breaks ties by position: subject and object, which are selective
                # once a node is bound, come before the predicate.
                return (f"{edge} {RDF.subject.n3()} {a} ; {RDF.object.n3()} {b} ; "
                        f"{RDF.predicate.n3()} {predicate} ; a {RDF.Statement.n3()} . {a} {predicate} {b} .")
        else:
            def oriented(a, b):
                return f"{a} {predicate} {b} ."

        lines, filters = [], []
        if hop.direction != "any":
            a, b = (source, target) if hop.direction == "out" else (target, source)
            lines.append(f"{{ {oriented(a, b)} }}")
            self.edge_ends[hop.rel] = (a, b, None)
        else:
            # The branches only bind a constant flag. rdflib returns wrong results when a
            # UNION branch inside EXISTS holds a FILTER, or a BIND of an outer variable.
            flag = f"?rev{len(self.edge_ends)}"
            self.edge_ends[hop.rel] = (source, target, flag)
            lines.append(f"{{ {oriented(source, target)} BIND(false AS {flag}) }} UNION "
                         f"{{ {oriented(target, source)} BIND(true AS {flag}) }}")
            # A self-loop matches both branches; keep one.
            filters.append(f"FILTER(!({flag} && sameTerm({source}, {target})))")
        if not self.reified:
            filters.append(f"FILTER(!isLiteral({source}) && !isLiteral({target}))")
        return lines, filters

    def ends(self, rel: Rel) -> tuple:
        """SPARQL expressions for the subject and object of the triple a hop matched."""
        a, b, flag = self.edge_ends[rel]
        return (a, b) if flag is None else (f"IF({flag}, {b}, {a})", f"IF({flag}, {a}, {b})")

    def lookups(self, variable: Variable) -> list:
        """OPTIONAL lookups for the properties that conditions read from a variable."""
        lines = []
        for key, target in self.properties.get(variable, {}).items():
            predicate = self.vocabulary.property_iri(key).n3()
            lines.append(f"OPTIONAL {{ {self.name(variable)} {predicate} {target} . "
                         f"FILTER(isLiteral({target})) }}")
        return lines

    def anchor(self, pattern: Pattern, conditions: tuple) -> tuple:
        """Pick a node that an equality filter pins down, to start the query from.

        Returns ``(variable, its group, the remaining conditions)``. Without this, the
        filter runs after every path in the graph has been enumerated.
        """
        for variable in pattern.nodes:
            if variable._label is None and not self.reified:
                continue
            own = [c for c in conditions if _only_reads(c, variable)]
            if not any(isinstance(c, Membership) and not c.negated
                       or isinstance(c, Comparison) and c.op == "==" for c in own):
                continue
            label = NODE if variable._label is None else self.vocabulary.label_iri(variable._label.name)
            body = [f"{self.name(variable)} a {label.n3()} .", *self.lookups(variable),
                    *self.filters(tuple(own), {variable})]
            rest = tuple(c for c in conditions if not any(c is used for used in own))
            return variable, ["{", *_indent(body), "}"], rest
        return None, [], conditions

    def scope(self, pattern: Pattern, bound: set, simple: bool, anchor: Variable | None = None) -> list:
        """Triple patterns and property lookups for one scope (without its conditions).

        An ``anchor`` already has its label and properties, from :meth:`anchor`.
        """
        lines = []
        new = [v for v in pattern.variables() if v not in bound]
        new_set = set(new)
        endpoints = {v for hop in pattern.hops for v in (hop.source, hop.target)}
        untyped = set(new) - {anchor}

        def type_of(node) -> list:
            if node not in untyped or node._label is None:
                return []
            untyped.discard(node)
            return [f"{{ {self.name(node)} a {self.vocabulary.label_iri(node._label.name).n3()} . }}"]

        for node in pattern.nodes:
            if node in new_set and node not in endpoints and node is not anchor:
                if node._label is None:
                    if not self.reified:
                        raise Untranslatable("an unlabelled node without a hop needs edges='reified'")
                    lines.append(f"{{ {self.name(node)} a {NODE.n3()} . }}")
                lines += type_of(node)
        # Every hop and label is its own group, hops in an order that stays connected.
        # rdflib joins groups in the order written, passing bindings along, but orders one
        # large basic pattern only by how many variables are unbound, which builds
        # cartesian products (seconds instead of milliseconds on a three-hop query).
        filters = []
        for hop in _connected(pattern.hops, bound if anchor is None else bound | {anchor}):
            matched, kept = self.hop(hop)
            lines += matched + type_of(hop.source) + type_of(hop.target)
            filters += kept
        lines += filters

        # Cypher's rule: one edge is not used twice within a scope.
        for i, first in enumerate(pattern.hops):
            for second in pattern.hops[i + 1:]:
                if first.rel._type != second.rel._type:
                    continue
                if self.reified:
                    lines.append(f"FILTER(!sameTerm({self.name(first.rel)}, {self.name(second.rel)}))")
                else:
                    (a, b), (c, d) = self.ends(first.rel), self.ends(second.rel)
                    lines.append(f"FILTER(!(sameTerm({a}, {c}) && sameTerm({b}, {d})))")
        if simple:
            for i, first in enumerate(pattern.nodes):
                for second in pattern.nodes[i + 1:]:
                    if first in new_set or second in new_set:
                        lines.append(f"FILTER(!sameTerm({self.name(first)}, {self.name(second)}))")

        # Each property is looked up in the scope that introduces its variable.
        for variable in new:
            if variable is not anchor:
                lines += self.lookups(variable)
        return lines

    def filters(self, conditions: tuple, bound: set) -> list:
        return [f"FILTER({self.condition(c, bound)})" for c in conditions]

    # --- expressions and conditions -------------------------------------------------------

    def value(self, operand) -> str:
        if isinstance(operand, PropertyRef):
            return self.property(operand)
        if isinstance(operand, Variable):
            return self.name(operand)
        if isinstance(operand, Arithmetic):
            left, right = self.value(operand.left), self.value(operand.right)
            guard = f"isNumeric({left}) && isNumeric({right})"
            if operand.op == "/":
                guard += f" && {right} != 0"
                result = f"{XSD.double.n3()}({left}) / {XSD.double.n3()}({right})"
            elif operand.op == "*":
                # The new right operand is a double exactly when either side is one, since
                # ``right - right`` is then 0.0. Multiplication commutes, so the swap is safe.
                result = f"{right} * ({left} + ({right} - {right}))"
            else:
                result = f"{left} {operand.op} {right}"
            return f"IF({guard}, {result}, {_ERROR})"
        if isinstance(operand, Expr):
            raise Untranslatable(f"cannot translate {operand!r}")
        return _string(operand) if isinstance(operand, str) else Literal(operand).n3()

    def comparison(self, left, op: str, right) -> str:
        if isinstance(left, Variable):
            same = f"sameTerm({self.name(left)}, {self.name(right)})"
            return same if op == "==" else f"(!{same})"
        a, b = self.value(left), self.value(right)
        # The guard is true when both sides have the same FIRE kind, false when they do
        # not, and an error when either side is unbound or failed.
        if isinstance(right, Expr):
            guard = f"{_kind(a)} = {_kind(b)}"
        elif values.kind(right) == "number":
            # isNumeric alone is not enough: rdflib returns false for an unbound variable.
            guard = f"isNumeric({a}) || datatype({a}) = {_NO_DATATYPE}"
        else:
            guard = f"datatype({a}) = {_DATATYPE_OF[values.kind(right)].n3()}"
        if op == "==":
            return f"IF({guard}, {a} = {b}, false)"
        if op == "!=":
            return f"IF({guard}, {a} != {b}, true)"
        return f"IF({guard}, {a} {op} {b}, {_ERROR})"

    def condition(self, condition: Condition, bound: set, negate: bool = False) -> str:
        """The expression for a condition, or for its negation.

        Chains are flattened and double negations removed, because rdflib's parser is
        recursive and runs out of stack on deeply nested expressions. AND is written as
        NOT (NOT a OR NOT b): rdflib's ``&&`` raises on ``error && false``, where SPARQL
        says false. Its ``||`` handles errors correctly.
        """
        if isinstance(condition, Negation):
            return self.condition(condition._inner, bound, not negate)
        if isinstance(condition, AnyOf):
            body = " || ".join(self.condition(c, bound) for c in _chain(condition, AnyOf))
            return f"(!({body}))" if negate else f"({body})"
        if isinstance(condition, AllOf):
            body = " || ".join(self.condition(c, bound, True) for c in _chain(condition, AllOf))
            return f"({body})" if negate else f"(!({body}))"
        atom = self.atom(condition, bound)
        return f"(!({atom}))" if negate else atom

    def atom(self, condition: Condition, bound: set) -> str:
        if isinstance(condition, Comparison):
            return self.comparison(condition.left, condition.op, condition.right)
        if isinstance(condition, IsBound):
            test = f"BOUND({self.value(condition.expr)})"
            return f"(!{test})" if condition.negated else test
        if isinstance(condition, Membership):
            if condition.options:
                options = sorted(condition.options, key=values.sort_key)
                found = " || ".join(self.comparison(condition.expr, "==", option) for option in options)
            else:
                found = f"IF(BOUND({self.value(condition.expr)}), false, {_ERROR})"
            return f"(!({found}))" if condition.negated else f"({found})"
        if isinstance(condition, Exists):
            sub = condition.pattern
            inner_bound = bound | set(sub.variables())
            body = self.scope(sub, bound, sub.is_simple) + self.filters(sub.conditions, inner_bound)
            return "\n".join(["EXISTS {", *_indent(body), "}"])
        if isinstance(condition, Opaque):
            raise Untranslatable(
                f"{condition!r} wraps arbitrary Python and only runs in memory. "
                "Use Nom comparisons (_ > 5) and & | ~ to build translatable conditions.")
        raise Untranslatable(f"cannot translate {condition!r}")

    # --- the query ------------------------------------------------------------------------

    def translate(self) -> SparqlQuery:
        pattern = self.pattern
        pattern.validate()
        if not self.reified:
            selected = [e for _, e in pattern.selection or ()] + [k.expr for k in pattern.order]
            if any(isinstance(v, Rel) for expr in selected for v in expr.variables()):
                raise Untranslatable("selecting an edge or its properties needs edges='reified'")
        for part in (pattern, *pattern.optionals):
            for condition in part.conditions:
                self.collect_properties(condition)
        for variable in pattern.all_variables():
            self.name(variable)

        required = set(pattern.variables())
        early, late = split_conditions(pattern)
        anchor, group, early = self.anchor(pattern, early)
        body = group + self.scope(pattern, set(), pattern.is_simple, anchor)
        if pattern.optionals:
            # Filter the required matches first, so optional parts only run for survivors.
            body = ["{", *_indent(body + self.filters(early, required)), "}"]
        else:
            body += self.filters(early, required)

        bound = set(required)
        introduced: dict = {}  # node variable -> index of the optional part that introduced it
        parts = []
        for index, part in enumerate(pattern.optionals):
            depends = sorted({introduced[n] for n in part.nodes if n in introduced})
            inner = self.scope(part, bound, pattern.is_simple or part.is_simple)
            inner += self.filters(part.conditions, bound | set(part.variables()))
            for node in part.nodes:
                if node not in bound:
                    introduced[node] = index
            bound |= set(part.variables())
            parts.append((inner, depends))
        needed = {d for _, depends in parts for d in depends}
        for index, (inner, depends) in enumerate(parts):
            if index in needed:
                inner.append(f"BIND(true AS ?m{index})")
            inner += [f"FILTER(BOUND(?m{d}))" for d in depends]
            body += ["OPTIONAL {", *_indent(inner), "}"]

        body += self.filters(late, bound)

        columns = tuple((v, self.name(v)[1:]) for v in pattern.all_variables()
                        if self.reified or not isinstance(v, Rel))
        plain_edges = () if self.reified else tuple(
            (rel, a[1:], b[1:], None if flag is None else flag[1:])
            for rel, (a, b, flag) in self.edge_ends.items() if rel in set(pattern.all_variables()))
        names = [name for _, name in columns]
        names += [n for _, *parts in plain_edges for n in parts if n is not None]
        select = " ".join(f"?{name}" for name in dict.fromkeys(names))
        text = "\n".join([f"SELECT {select}", "WHERE {", *_indent(body), "}"])
        return SparqlQuery(text, columns, plain_edges)


def to_sparql(pattern: Pattern, vocabulary: Vocabulary | None = None, edges: str = "reified") -> SparqlQuery:
    return _Translator(pattern, vocabulary or Vocabulary(), edges).translate()


def run_sparql(pattern: Pattern, source: rdflib.Graph, vocabulary: Vocabulary | None = None,
               edges: str = "reified") -> list:
    """Run a pattern against RDF. Rows are the same as ``pattern.run(graph)`` gives."""
    vocabulary = vocabulary or Vocabulary()
    query = to_sparql(pattern, vocabulary, edges)
    nodes: dict = {}

    def node(term):
        if term not in nodes:
            id, labels, properties, iri, _relations = read_node(source, term, vocabulary)
            nodes[term] = Graph().add_node(id, labels, properties, iri=iri)
        return nodes[term]

    types = {hop.rel: hop.rel._type for part in (pattern, *pattern.optionals) for hop in part.hops}
    matches = []
    for row in source.query(query.text):
        found = row.asdict()
        env: dict = {}
        for variable, name in query.columns:
            term = found.get(name)
            if term is None:
                env[variable] = None
            elif not isinstance(variable, Rel):
                env[variable] = node(term)
            else:
                ends = [node(source.value(term, end)).id for end in (RDF.subject, RDF.object)]
                properties = freeze_properties(read_edge_properties(source, term, vocabulary))
                env[variable] = Edge(vocabulary.edge_id(term), types[variable], *ends, properties)
        for rel, source_name, target_name, flag in query.plain_edges:
            if any(n is not None and n not in found for n in (source_name, target_name, flag)):
                env[rel] = None
                continue
            a, b = node(found[source_name]).id, node(found[target_name]).id
            if flag is not None and found[flag].toPython():
                a, b = b, a
            env[rel] = Edge(f"{a}|{types[rel]}|{b}", types[rel], a, b, freeze_properties({}))
        matches.append(env)
    return project(pattern, matches)
