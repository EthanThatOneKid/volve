"""Random property graphs and random FIRE patterns, for comparing the two backends.

Deliberately nasty: missing and mixed-type properties, self-loops, parallel edges,
chained optional parts, negated sub-patterns and arithmetic.
"""

import random
from datetime import date, datetime
from decimal import Decimal

from volve import Nom
from volve.fire import Graph, Label, NodeVar, Pattern, Rel, avg, collect, count, greatest, least, total
from volve.fire.sparql import to_sparql

_ = Nom()

VALUES = [0, 1, 2, -3, 1.0, 2.5, 0.1, Decimal("1"), Decimal("0.1"), True, False, "1", "a", "b", "", 'q"\\\n}',
          date(2026, 1, 1), date(2025, 6, 30), datetime(2026, 1, 1, 12, 30),
          "a\tb", "\\u0041", 'x\n\\"', 0.2, 3]
NUMBERS = [0, 1, 2, -3, 1.0, 2.5, Decimal("1.5"), 3, 0.1, 0.2]


def _without_decimals(values: list) -> list:
    """Neo4j has no decimal type."""
    return [v for v in values if not isinstance(v, Decimal)]


def random_graph(rng: random.Random, parallel: bool = True, values: list = VALUES,
                 numbers: list = NUMBERS) -> Graph:
    g = Graph()
    names = [f"n{i}" for i in range(rng.choice([1, 2, 3, 4, 4, 5, 5]))]
    for name in names:
        labels = rng.choice([(), ("A",), ("B",), ("A", "B"), ("A", "B"), ("A",)])
        properties = {}
        if rng.random() < 0.8:
            properties["v"] = rng.choice(values)
        if rng.random() < 0.7:
            properties["w"] = rng.choice(numbers)
        g.add_node(name, labels, properties)
    seen = set()
    for _edge in range(rng.choice([0, 2, 4, 5, 6, 7, 8, 9])):
        source, type, target = rng.choice(names), rng.choice("RRS"), rng.choice(names)
        if not parallel and (source, type, target) in seen:
            continue
        seen.add((source, type, target))
        properties = {"k": rng.choice(values)} if parallel and rng.random() < 0.6 else {}
        g.add_edge(source, type, target, properties)
    return g


class Builder:
    def __init__(self, rng: random.Random, edge_properties: bool, values: list = VALUES,
                 numbers: list = NUMBERS) -> None:
        self.rng, self.edge_properties = rng, edge_properties
        self.values, self.numbers = values, numbers

    def variable(self) -> NodeVar:
        label = self.rng.choice([None, None, None, "A", "B"])
        return NodeVar(None if label is None else Label(label))

    def hop(self, source: NodeVar, target: NodeVar):
        """Return (pattern, rel)."""
        rel = Rel(self.rng.choice("RRS"))
        direction = self.rng.choice(["out", "in", "any"])
        if direction == "out":
            return source[rel:](target), rel
        if direction == "in":
            return source[:rel](target), rel
        return source[rel](target), rel

    def path(self, known: list, length: int):
        """A connected pattern that starts at a known variable."""
        pattern, rels, nodes = None, [], list(known)
        for _step in range(length):
            source = self.rng.choice(nodes)
            target = self.rng.choice(nodes) if self.rng.random() < 0.25 else self.variable()
            step, rel = self.hop(source, target)
            pattern = step if pattern is None else pattern & step
            rels.append(rel)
            if not any(n is target for n in nodes):
                nodes.append(target)
        used = {v for hop in pattern.hops for v in (hop.source, hop.target)}
        return pattern, [n for n in nodes if n in used], rels

    def number(self, nodes: list):
        node = self.rng.choice(nodes)
        operator = self.rng.choice("+-*/")
        other = self.rng.choice([self.rng.choice(nodes)["w"], self.rng.choice(self.numbers)])
        left = node[self.rng.choice("vw")]
        if operator == "+":
            return left + other
        if operator == "-":
            return left - other
        if operator == "*":
            return left * other
        return left / other

    def atom(self, nodes: list, rels: list, depth: int):
        rng = self.rng
        node, other = rng.choice(nodes), rng.choice(nodes)
        prop = node[rng.choice("vw")]
        if rels and self.edge_properties and rng.random() < 0.15:
            prop = rng.choice(rels)["k"]
        op = rng.choice(["==", "!=", "<", "<=", ">", ">="])
        kind = rng.choice(["constant", "constant", "constant", "property", "node", "bound", "member",
                           "arithmetic", "pod", "exists" if depth > 0 else "constant"])
        compare = {"==": lambda a, b: a == b, "!=": lambda a, b: a != b, "<": lambda a, b: a < b,
                   "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}[op]
        if kind == "constant":
            return compare(prop, rng.choice(self.values))
        if kind == "property":
            return compare(prop, other[rng.choice("vw")])
        if kind == "node":
            return node == other if rng.random() < 0.5 else node != other
        if kind == "bound":
            return prop == None if rng.random() < 0.5 else prop != None  # noqa: E711
        if kind == "member":
            options = set(rng.sample(self.values, rng.randint(0, 3)))
            return prop == options if rng.random() < 0.5 else prop != options
        if kind == "arithmetic":
            return compare(self.number(nodes), rng.choice(self.numbers))
        if kind == "pod":
            pod = (_ > rng.choice(self.numbers)) & ~(_ >= rng.choice(self.numbers)) | (_ < rng.choice(self.values))
            return prop == pod if rng.random() < 0.5 else prop != pod
        sub, sub_nodes, sub_rels = self.path([node], rng.randint(1, 2))
        if rng.random() < 0.7:
            sub = sub.where(self.condition(sub_nodes + [other], sub_rels, depth - 1))
        if rng.random() < 0.2:
            sub = sub.simple()
        return ~sub if rng.random() < 0.5 else sub.exists()

    def condition(self, nodes: list, rels: list, depth: int = 1):
        if depth > 0 and self.rng.random() < 0.4:
            left, right = self.condition(nodes, rels, depth - 1), self.condition(nodes, rels, depth - 1)
            combined = left & right if self.rng.random() < 0.5 else left | right
            return ~combined if self.rng.random() < 0.3 else combined
        atom = self.atom(nodes, rels, depth)
        return ~atom if self.rng.random() < 0.25 else atom

    def pattern(self) -> Pattern:
        rng = self.rng
        start = self.variable()
        if rng.random() < 0.15:
            pattern, nodes, rels = Pattern.starting_at(start), [start], []
        else:
            pattern, nodes, rels = self.path([start], rng.choice([1, 1, 2, 2, 3]))
        for _extra in range(rng.choice([0, 0, 0, 1, 1, 2])):
            pattern = pattern.where(self.condition(nodes, rels))

        known, optional_nodes = list(nodes), []
        for _part in range(rng.choice([0, 0, 1, 2])):
            # Sometimes continue from a variable that only an earlier optional part binds.
            anchor = rng.choice(optional_nodes) if optional_nodes and rng.random() < 0.6 else rng.choice(nodes)
            part, part_nodes, part_rels = self.path([anchor], rng.randint(1, 2))
            if rng.random() < 0.5:
                part = part.where(self.condition(part_nodes + [rng.choice(known)], part_rels))
            pattern = pattern.optional(part)
            fresh = [n for n in part_nodes if not any(n is k for k in known)]
            optional_nodes += fresh
            known += fresh
        if optional_nodes and rng.random() < 0.4:
            # A condition after the optional parts; exists conditions may not see optional variables.
            pattern = pattern.where(self.condition(known, [], depth=0)
                                    if rng.random() < 0.5 else rng.choice(optional_nodes)["w"] != None)  # noqa: E711
        if rng.random() < 0.2:
            pattern = pattern.simple()
        return pattern


def random_projection(rng: random.Random, pattern: Pattern) -> Pattern:
    """Random columns, grouping, DISTINCT, ordering and limits.

    Aggregates that need one kind of value read ``w``, which only holds numbers.
    """
    variables = pattern.all_variables()
    nodes = [v for v in variables if not isinstance(v, Rel)]
    rels = [v for v in variables if isinstance(v, Rel)]

    def column():
        choices = [lambda: rng.choice(nodes)[rng.choice("vw")], lambda: rng.choice(nodes),
                   lambda: rng.choice(nodes)["w"] * 2, lambda: rng.choice(nodes)["v"]]
        if rels:
            choices += [lambda: rng.choice(rels), lambda: rng.choice(rels)["k"]]
        return rng.choice(choices)()

    def aggregate():
        node = rng.choice(nodes)
        choices = [lambda: count(), lambda: count(node), lambda: count(node["v"](_)), lambda: collect(node["v"]),
                   lambda: collect(node["v"](_)), lambda: collect(node), lambda: total(node["w"]),
                   lambda: avg(node["w"]), lambda: least(node["w"]), lambda: greatest(node["w"]),
                   lambda: total(node["w"] * node["w"])]
        if rels:
            rel = rng.choice(rels)
            choices += [lambda: collect(rel), lambda: count(rel)]
        return rng.choice(choices)()

    mode = rng.choice(["none", "plain", "plain", "distinct", "aggregate", "aggregate", "aggregate"])
    columns = [] if mode == "none" else [column() for _i in range(rng.randint(0 if mode == "aggregate" else 1, 2))]
    if mode == "aggregate":
        columns += [aggregate() for _i in range(rng.randint(1, 2))]
    if columns:
        if rng.random() < 0.5:
            pattern = pattern.select({f"c{i}": expr for i, expr in enumerate(columns)})
        else:
            pattern = pattern.select(*columns)
    if mode == "distinct":
        pattern = pattern.distinct()
    for _key in range(rng.choice([0, 0, 1, 2])):
        if mode in ("distinct", "aggregate"):
            expr = rng.choice(columns)
            if mode == "aggregate" and rng.random() < 0.3:
                expr = aggregate()
        else:
            expr = column()
        pattern = pattern.order_by(-expr if rng.random() < 0.5 else +expr)
    if rng.random() < 0.25:
        pattern = pattern[rng.randint(0, 2):rng.choice([None, 1, 3, 5])]
    return pattern


def random_case(seed: int, plain: bool = False, target: str = "sparql"):
    """A (graph, pattern) pair that passes validation and suits the target.

    SPARQL cases have no selection (projection is shared Python code there). Cypher
    cases do, because the database performs it.
    """
    rng = random.Random(seed)
    values, numbers = VALUES, NUMBERS
    if target == "cypher":
        values, numbers = _without_decimals(VALUES), _without_decimals(NUMBERS)
    graph = random_graph(rng, parallel=not plain, values=values, numbers=numbers)
    while True:
        pattern = Builder(rng, not plain, values, numbers).pattern()
        try:
            if target == "cypher":
                pattern = random_projection(rng, pattern)
            pattern.validate()
            if plain:
                to_sparql(pattern, edges="plain")  # some shapes need rdf:Statements
        except (TypeError, ValueError):
            continue
        return graph, pattern
