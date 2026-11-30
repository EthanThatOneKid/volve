"""FIRE: graph queries for Volve.

The core here has no third-party dependencies. RDF and SPARQL support lives in
``volve.fire.rdf`` and ``volve.fire.sparql``, which use rdflib. See docs/fire.md.
"""

from .expr import Condition, avg, collect, count, matches, max_, min_, sum_
from .graph import Edge, Graph, Node
from .pattern import Label, NodeVar, Pattern, Rel
from .project import Match

__all__ = [
    "Condition",
    "Edge",
    "Graph",
    "Label",
    "Match",
    "Node",
    "NodeVar",
    "Pattern",
    "Rel",
    "avg",
    "collect",
    "count",
    "matches",
    "max_",
    "min_",
    "sum_",
]
