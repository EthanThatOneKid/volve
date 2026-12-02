"""Translate FIRE patterns to Cypher, and run them on Neo4j.

The whole query runs in the database: matching, grouping, DISTINCT, ordering and limits.

::

    load(graph, session)                 # copy a Volve graph into the database
    run_cypher(pattern, session)         # rows as pattern.run(graph); see docs/fire.md
    print(to_cypher(pattern))            # needs no database

This module imports nothing from Neo4j: pass it a session from the official driver
(``pip install "volve[neo4j]"``). Tested with Neo4j 2026.10.

Values are always sent as parameters. Names (labels, types, property keys) are quoted,
and a name containing a backslash is refused, because Neo4j expands ``\\uXXXX`` even
inside quotes.

Where Neo4j and FIRE differ, the query is written to behave like FIRE: ``/`` is true
division, division by zero and arithmetic on non-numbers give null, null is not "in" an
empty list, and values of different kinds sort booleans, numbers, strings, dates.

Nodes and edges written by :func:`load` keep their Volve id in the ``_volve_id``
property, and a node with an explicit IRI keeps it in ``_volve_iri``. Queries cannot
read either name as a property. Elsewhere the database's element id is used.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from types import MappingProxyType

from .expr import (AllOf, AnyOf, Aggregate, Arithmetic, Comparison, Condition, Distinct, Exists, Expr, IsBound,
                   Membership, Negation, Opaque, PropertyRef, Untranslatable, Variable)
from .graph import Edge, Graph, Node
from .pattern import Pattern, Rel, contains_aggregate, split_conditions
from .project import Match

ID = "_volve_id"
IRI = "_volve_iri"
_OWN_KEYS = (ID, IRI)  # Volve's bookkeeping, not properties of the graph
_INT64 = range(-(2 ** 63), 2 ** 63)
_NUMBER = ("INTEGER NOT NULL", "FLOAT NOT NULL")
# The order FIRE sorts kinds in (volve.fire.values).
_RANKS = (("BOOLEAN NOT NULL",), _NUMBER, ("STRING NOT NULL",), ("DATE NOT NULL",), ("LOCAL DATETIME NOT NULL",))


@dataclass(frozen=True)
class CypherQuery:
    """Cypher text with its parameters and result column names."""
    text: str
    parameters: dict
    columns: tuple  # result column names, in order

    def __str__(self) -> str:
        return self.text


def quote(name: str) -> str:
    """A label, relationship type or property key as a quoted Cypher name."""
    if "\\" in name:
        raise Untranslatable(f"names containing a backslash are not supported in Cypher: {name!r}")
    return "`" + name.replace("`", "``") + "`"


def _database_value(value):
    """A Python value Neo4j can store or compare, refusing anything it would change."""
    if isinstance(value, (bool, str, float)) or value is None:
        return value
    if isinstance(value, int):
        if value not in _INT64:
            raise Untranslatable(f"Neo4j integers are 64-bit, got {value}")
        return value
    if isinstance(value, datetime):
        if value.utcoffset() is not None:
            raise Untranslatable("timezone-aware datetimes are not supported yet")
        return value
    if isinstance(value, date):
        return value
    raise Untranslatable(f"Neo4j cannot hold a {type(value).__name__} exactly: {value!r}")


def _is(term: str, types: tuple) -> str:
    return "(" + " OR ".join(f"{term} IS :: {t}" for t in types) + ")"


def _rank(term: str) -> str:
    """The position of a value's kind in FIRE's sort order; null for null."""
    whens = " ".join(f"WHEN {_is(term, types)} THEN {rank}" for rank, types in enumerate(_RANKS))
    return f"CASE {whens} END"


def _identity(term: str) -> str:
    return f"coalesce({term}.{ID}, elementId({term}))"


def _indent(lines: list) -> list:
    return ["  " + line for line in lines]


class _Translator:
    def __init__(self, pattern: Pattern, exact: bool) -> None:
        self.pattern, self.exact = pattern, exact
        self.names: dict = {}
        self.parameters: dict = {}

    def name(self, variable: Variable) -> str:
        if variable not in self.names:
            prefix = "r" if isinstance(variable, Rel) else "n"
            self.names[variable] = f"{prefix}{len(self.names)}"
        return self.names[variable]

    def parameter(self, value) -> str:
        name = f"p{len(self.parameters)}"
        self.parameters[name] = value
        return f"${name}"

    # --- expressions and conditions -------------------------------------------------------

    def value(self, operand) -> str:
        if isinstance(operand, PropertyRef):
            if operand.name in _OWN_KEYS:
                raise Untranslatable(f"{operand.name!r} is reserved for Volve's own use in Neo4j")
            return f"{self.name(operand.variable)}.{quote(operand.name)}"
        if isinstance(operand, Variable):
            return self.name(operand)
        if isinstance(operand, Arithmetic):
            left, right = self.value(operand.left), self.value(operand.right)
            guard = f"{_is(left, _NUMBER)} AND {_is(right, _NUMBER)}"
            if operand.op == "/":
                return f"CASE WHEN {guard} AND {right} <> 0 THEN toFloat({left}) / {right} END"
            return f"CASE WHEN {guard} THEN {left} {operand.op} {right} END"
        if isinstance(operand, Expr):
            raise Untranslatable(f"cannot translate {operand!r}")
        return self.parameter(_database_value(operand))

    def condition(self, condition: Condition, bound: set) -> str:
        if isinstance(condition, AllOf):
            return f"({self.condition(condition._left, bound)} AND {self.condition(condition._right, bound)})"
        if isinstance(condition, AnyOf):
            return f"({self.condition(condition._left, bound)} OR {self.condition(condition._right, bound)})"
        if isinstance(condition, Negation):
            return f"NOT ({self.condition(condition._inner, bound)})"
        if isinstance(condition, Comparison):
            op = {"==": "=", "!=": "<>"}.get(condition.op, condition.op)
            return f"{self.value(condition.left)} {op} {self.value(condition.right)}"
        if isinstance(condition, IsBound):
            return f"{self.value(condition.expr)} IS {'' if condition.negated else 'NOT '}NULL"
        if isinstance(condition, Membership):
            term = self.value(condition.expr)
            if condition.options:
                options = self.parameter([_database_value(v) for v in condition.options])
                found = f"{term} IN {options}"
            else:
                found = f"CASE WHEN {term} IS NOT NULL THEN false END"
            return f"NOT ({found})" if condition.negated else f"({found})"
        if isinstance(condition, Exists):
            sub = condition.pattern
            body = self.match("MATCH", sub, bound, sub.is_simple, sub.conditions)
            return "\n".join(["EXISTS {", *_indent(body), "}"])
        if isinstance(condition, Opaque):
            raise Untranslatable(
                f"{condition!r} wraps arbitrary Python and only runs in memory. "
                "Use Nom comparisons (_ > 5) and & | ~ to build translatable conditions.")
        raise Untranslatable(f"cannot translate {condition!r}")

    # --- clauses --------------------------------------------------------------------------

    def match(self, keyword: str, pattern: Pattern, bound: set, simple: bool, conditions: tuple) -> list:
        """One MATCH clause. Neo4j itself keeps a relationship from being used twice in it."""
        new = {v for v in pattern.variables() if v not in bound}
        labelled: set = set()

        def node(variable) -> str:
            text = self.name(variable)
            if variable in new and variable not in labelled and variable._label is not None:
                labelled.add(variable)
                text += f":{quote(variable._label.name)}"
            return f"({text})"

        paths = []
        for hop in pattern.hops:
            left = "<-" if hop.direction == "in" else "-"
            right = "->" if hop.direction == "out" else "-"
            source = node(hop.source)
            edge = f"[{self.name(hop.rel)}:{quote(hop.rel._type)}]"
            paths.append(f"{source}{left}{edge}{right}{node(hop.target)}")
        endpoints = {v for hop in pattern.hops for v in (hop.source, hop.target)}
        paths += [node(n) for n in pattern.nodes if n not in endpoints]

        inner = bound | set(pattern.variables())
        tests = []
        if simple:
            for i, first in enumerate(pattern.nodes):
                for second in pattern.nodes[i + 1:]:
                    if first in new or second in new:
                        tests.append(f"{self.name(first)} <> {self.name(second)}")
        tests += [self.condition(c, inner) for c in conditions]
        lines = [f"{keyword} " + ", ".join(paths)]
        if tests:
            lines.append("WHERE " + "\n  AND ".join(tests))
        return lines

    # --- projection -----------------------------------------------------------------------

    def element(self, variable: Variable) -> str:
        """The returned form of a variable. An edge carries the ids of its two ends."""
        name = self.name(variable)
        if not isinstance(variable, Rel):
            return name
        return (f"CASE WHEN {name} IS NOT NULL THEN {{edge: {name}, source: {_identity(f'startNode({name})')}, "
                f"target: {_identity(f'endNode({name})')}}} END")

    def output(self, expr: Expr) -> str:
        if isinstance(expr, Distinct):
            return self.output(expr.inner)
        if isinstance(expr, Variable):
            return self.element(expr)
        if isinstance(expr, Aggregate):
            if expr.argument is None:
                return "count(*)"
            if isinstance(expr.argument, Variable):
                if expr.function not in ("count", "collect"):
                    raise Untranslatable(f"{expr.spelling}() of a node or edge is not supported in Cypher")
                inner = self.name(expr.argument) if expr.function == "count" else self.element(expr.argument)
            else:
                inner = self.value(expr.argument)
            return f"{expr.function}({'DISTINCT ' if expr.distinct else ''}{inner})"
        return self.value(expr)

    def canonical(self) -> str:
        """A list that sorts matches in the same order as the in-memory executor."""
        def identity(term: str) -> str:
            return f"coalesce({term}.{ID}, elementId({term}), '')"

        terms = []
        for variable in self.pattern.all_variables():
            name = self.name(variable)
            if isinstance(variable, Rel):
                terms += [identity(f"startNode({name})"), f"coalesce(type({name}), '')",
                          identity(f"endNode({name})")]
            terms.append(identity(name))
        return "[" + ", ".join(terms) + "]"

    def sort_terms(self, expr: Expr, term: str, descending: bool) -> list:
        direction = " DESC" if descending else ""
        if isinstance(expr, Variable):  # nodes and edges sort by id
            element = f"{term}.edge" if isinstance(expr, Rel) else term
            return [_identity(element) + direction]
        if isinstance(expr, Aggregate) and expr.function == "collect":
            # Neo4j would order the list's contents its own way (edges by internal id).
            if isinstance(expr.argument, Variable):
                element = "item.edge" if isinstance(expr.argument, Rel) else "item"
                return [f"[item IN {term} | {_identity(element)}]{direction}"]
            if self.exact:
                return [f"[item IN {term} | [{_rank('item')}, item]]{direction}"]
            return [term + direction]
        mixed = isinstance(expr, PropertyRef) or (isinstance(expr, Aggregate) and expr.function in ("min", "max"))
        if mixed and self.exact:
            return [_rank(term) + direction, term + direction]
        return [term + direction]

    def projection(self) -> tuple:
        pattern = self.pattern
        if pattern.selection is None:
            items = [(None, variable) for variable in pattern.all_variables()]
        else:
            items = list(pattern.selection)
        exprs = [expr for _, expr in items]
        columns = tuple(f"c{i}" for i in range(len(items)))
        grouped = pattern.selection is not None and (
            pattern.is_distinct
            or any(isinstance(e, Distinct) or contains_aggregate(e) for e in exprs)
            or any(contains_aggregate(k.expr) for k in pattern.order))
        selected = [f"{self.output(e)} AS {c}" for e, c in zip(exprs, columns)]
        lines, order, aliases, hidden = [], [], {}, []
        if grouped:
            for expr, column in zip(exprs, columns):
                aliases.setdefault(expr.key(), column)
        for index, key in enumerate(pattern.order):
            if grouped:
                term = aliases.get(key.expr.key())
                if term is None:  # an aggregate that is only ordered by
                    term = f"o{index}"
                    hidden.append(f"{self.output(key.expr)} AS {term}")
            else:
                term = self.element(key.expr) if isinstance(key.expr, Rel) else self.output(key.expr)
            order += self.sort_terms(key.expr, term, key.descending)

        if self.exact and grouped:
            # Sorting first, and ordering groups by their first match, keeps groups,
            # DISTINCT rows and collected lists in the same order as the in-memory executor.
            # It holds every match in memory, so skip it where order cannot show.
            keys = any(not contains_aggregate(e) for e in exprs)
            sensitive = any(isinstance(e, Aggregate) and e.function in ("collect", "min", "max")
                            for e in (*exprs, *(k.expr for k in pattern.order)))
            if keys or sensitive:
                lines.append(f"WITH *, {self.canonical()} AS volve_key ORDER BY volve_key")
            if keys:
                hidden.append("min(volve_key) AS volve_first")
                order.append("volve_first")
        elif self.exact:
            order.append(self.canonical())
        if grouped and hidden:
            lines.append("WITH " + ", ".join(selected + hidden))
            lines.append("RETURN " + ", ".join(columns))
        else:
            distinct = "DISTINCT " if grouped and not any(contains_aggregate(e) for e in exprs) else ""
            lines.append(f"RETURN {distinct}" + ", ".join(selected))
        if order:
            lines.append("ORDER BY " + ", ".join(order))
        if pattern.skip:
            lines.append(f"SKIP {pattern.skip}")
        if pattern.limit is not None:
            lines.append(f"LIMIT {pattern.limit}")
        return lines, columns

    def translate(self) -> CypherQuery:
        pattern = self.pattern
        pattern.validate()
        for variable in pattern.all_variables():
            self.name(variable)
        early, late = split_conditions(pattern)
        lines = self.match("MATCH", pattern, set(), pattern.is_simple, early)
        bound = set(pattern.variables())
        for part in pattern.optionals:
            lines += self.match("OPTIONAL MATCH", part, bound, pattern.is_simple or part.is_simple, part.conditions)
            bound |= set(part.variables())
        if late:
            # A WHERE directly after OPTIONAL MATCH would filter the optional part instead.
            lines.append("WITH * WHERE " + "\n  AND ".join(self.condition(c, bound) for c in late))
        projection, columns = self.projection()
        return CypherQuery("\n".join(lines + projection), dict(self.parameters), columns)


def to_cypher(pattern: Pattern, exact: bool = True) -> CypherQuery:
    """Translate a pattern.

    ``exact=False`` writes plainer Cypher that lets the database choose the order of
    unordered results: no sorting of every match to break ties, and values of different
    kinds sort Neo4j's way.
    """
    return _Translator(pattern, exact).translate()


# --- results ------------------------------------------------------------------------------


def _python(value):
    """A value from the driver as Volve returns it."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list):
        return [_python(item) for item in value]
    if hasattr(value, "labels"):  # before the dict test: driver nodes are mappings too
        id = value.get(ID) or value.element_id
        return Node(id, frozenset(value.labels), _properties(value), value.get(IRI))
    if isinstance(value, dict):  # an edge, as built by `element`
        relationship = value["edge"]
        return Edge(relationship.get(ID) or relationship.element_id, relationship.type,
                    value["source"], value["target"], _properties(relationship))
    if hasattr(value, "to_native") and getattr(value, "tzinfo", None) is None:
        native = value.to_native()
        if isinstance(native, date):
            return native
    raise TypeError(f"unsupported value from the database: {value!r}")


def _properties(element) -> Mapping:
    # List properties, common in existing databases, are returned as lists.
    return MappingProxyType({key: _python(item) for key, item in element.items() if key not in _OWN_KEYS})


def run_cypher(pattern: Pattern, session, exact: bool = True) -> list:
    """Run a pattern in the database.

    With ``exact`` (the default) rows are the same as ``pattern.run(graph)`` gives, apart
    from the differences listed in docs/fire.md. See :func:`to_cypher` for the
    alternative.
    """
    query = to_cypher(pattern, exact)
    rows = [[_python(record[column]) for column in query.columns] for record in session.run(query.text, query.parameters)]
    if pattern.selection is None:
        variables = pattern.all_variables()
        return [Match(dict(zip(variables, row))) for row in rows]
    names = [name for name, _ in pattern.selection]
    if names[0] is None:
        return [tuple(row) for row in rows]
    return [dict(zip(names, row)) for row in rows]


# --- moving graphs in and out -------------------------------------------------------------


def _stored(element) -> dict:
    for key in _OWN_KEYS:
        if key in element.properties:
            raise ValueError(f"{key!r} is reserved for Volve's own use")
    own = {ID: element.id}
    if isinstance(element, Node) and element.iri:
        own[IRI] = element.iri
    return {**own, **{key: _database_value(value) for key, value in element.properties.items()}}


def load(graph: Graph, session) -> None:
    """Add a Volve graph to the database, in one transaction. Nothing is deleted.

    Raises if a node id or edge id is already present, since results would become
    ambiguous. Graphs number their edges e1, e2 and so on unless told otherwise, so a
    second graph in the same database needs its own edge ids.
    """
    by_labels: dict = {}
    for node in graph.nodes():
        by_labels.setdefault(tuple(sorted(node.labels)), []).append({"id": node.id, "properties": _stored(node)})
    by_type: dict = {}
    for edge in graph.edges():
        by_type.setdefault(edge.type, []).append(edge)
    # Check every name and value before writing anything.
    node_batches = [("".join(f":{quote(label)}" for label in labels), rows) for labels, rows in by_labels.items()]
    edge_batches = [(quote(type), [(e.source, e.target, _stored(e)) for e in edges])
                    for type, edges in by_type.items()]

    def write(transaction) -> None:
        for kind, pattern, ids in [("a node", "(x)", [n.id for n in graph.nodes()]),
                                   ("an edge", "()-[x]->()", [e.id for e in graph.edges()])]:
            query = f"MATCH {pattern} WHERE x.{ID} IN $ids RETURN x.{ID} AS id LIMIT 1"
            found = transaction.run(query, ids=ids).single()
            if found is not None:
                raise ValueError(f"the database already has {kind} with Volve id {found['id']!r}")
        elements: dict = {}
        for labels, rows in node_batches:
            query = (f"UNWIND $rows AS row CREATE (n{labels}) SET n = row.properties "
                     "RETURN row.id AS id, elementId(n) AS element")
            for record in transaction.run(query, rows=rows):
                elements[record["id"]] = record["element"]
        for type, edges in edge_batches:
            rows = [{"source": elements[s], "target": elements[t], "properties": p} for s, t, p in edges]
            transaction.run(
                "UNWIND $rows AS row MATCH (a) WHERE elementId(a) = row.source "
                "MATCH (b) WHERE elementId(b) = row.target "
                f"CREATE (a)-[r:{type}]->(b) SET r = row.properties", rows=rows).consume()

    session.execute_write(write)


def read_graph(session) -> Graph:
    """Copy the whole database into a Volve graph. List properties are refused."""
    graph = Graph()
    for record in session.run(f"MATCH (n) RETURN n ORDER BY {_identity('n')}"):
        node = _python(record["n"])
        graph.add_node(node.id, sorted(node.labels), node.properties, iri=node.iri)
    query = (f"MATCH (a)-[r]->(b) RETURN r AS edge, {_identity('a')} AS source, {_identity('b')} AS target "
             f"ORDER BY {_identity('r')}")
    for record in session.run(query):
        edge = _python(dict(record))
        graph.add_edge(edge.source, edge.type, edge.target, edge.properties, id=edge.id)
    return graph
