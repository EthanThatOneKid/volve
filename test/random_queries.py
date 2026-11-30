"""Random property graphs and random FIRE patterns, for comparing the two backends.

Deliberately nasty: missing and mixed-type properties, self-loops, parallel edges,
chained optional parts, negated sub-patterns and arithmetic.
"""

import random
from datetime import date, datetime
from decimal import Decimal

from volve import Nom
from volve.fire import Graph, Label, NodeVar, Pattern, Rel
from volve.fire.sparql import to_sparql

_ = Nom()

VALUES = [0, 1, 2, -3, 1.0, 2.5, 0.1, Decimal("1"), Decimal("0.1"), True, False, "1", "a", "b", "", 'q"\\\n}',
          date(2026, 1, 1), date(2025, 6, 30), datetime(2026, 1, 1, 12, 30)]
NUMBERS = [0, 1, 2, -3, 1.0, 2.5, Decimal("1.5")]


def random_graph(rng: random.Random, parallel: bool = True) -> Graph:
    g = Graph()
    names = [f"n{i}" for i in range(rng.choice([1, 2, 3, 4, 4, 5, 5]))]
    for name in names:
        labels = rng.choice([(), ("A",), ("B",), ("A", "B"), ("A", "B"), ("A",)])
        properties = {}
        if rng.random() < 0.8:
            properties["v"] = rng.choice(VALUES)
        if rng.random() < 0.7:
            properties["w"] = rng.choice(NUMBERS)
        g.add_node(name, labels, properties)
    seen = set()
    for _edge in range(rng.choice([0, 2, 4, 5, 6, 7, 8, 9])):
        source, type, target = rng.choice(names), rng.choice("RRS"), rng.choice(names)
        if not parallel and (source, type, target) in seen:
            continue
        seen.add((source, type, target))
        properties = {"k": rng.choice(VALUES)} if parallel and rng.random() < 0.6 else {}
        g.add_edge(source, type, target, properties)
    return g


class Builder:
    def __init__(self, rng: random.Random, edge_properties: bool) -> None:
        self.rng, self.edge_properties = rng, edge_properties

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
        other = self.rng.choice([self.rng.choice(nodes)["w"], self.rng.choice(NUMBERS)])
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
            return compare(prop, rng.choice(VALUES))
        if kind == "property":
            return compare(prop, other[rng.choice("vw")])
        if kind == "node":
            return node == other if rng.random() < 0.5 else node != other
        if kind == "bound":
            return prop == None if rng.random() < 0.5 else prop != None  # noqa: E711
        if kind == "member":
            options = set(rng.sample(VALUES, rng.randint(0, 3)))
            return prop == options if rng.random() < 0.5 else prop != options
        if kind == "arithmetic":
            return compare(self.number(nodes), rng.choice(NUMBERS))
        if kind == "pod":
            pod = (_ > rng.choice(NUMBERS)) & ~(_ >= rng.choice(NUMBERS)) | (_ < rng.choice(VALUES))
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


def random_case(seed: int, plain: bool = False):
    """A (graph, pattern) pair that passes validation (and, if ``plain``, translates)."""
    rng = random.Random(seed)
    graph = random_graph(rng, parallel=not plain)
    while True:
        pattern = Builder(rng, edge_properties=not plain).pattern()
        try:
            pattern.validate()
            if plain:
                to_sparql(pattern, edges="plain")  # some shapes need rdf:Statements
        except ValueError:
            continue
        return graph, pattern
