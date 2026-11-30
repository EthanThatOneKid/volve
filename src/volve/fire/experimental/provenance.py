"""EXPERIMENTAL: record which source asserted each fact, using one named graph per source.

Nodes with the same IRI merge across sources. Edges do not: each source's edge keeps its
own statement, so a relationship asserted twice is two (parallel) edges in the union.
Sources that disagree about a property make that node unreadable in the union, which
raises rather than picking a winner; query the sources one at a time instead.
"""

from __future__ import annotations

import rdflib
from rdflib import Literal, URIRef

from ..graph import Graph
from ..values import plain
from ..pattern import Pattern
from ..rdf import Vocabulary, _checked, to_rdf
from ..sparql import run_sparql


class Provenance:
    """A dataset holding one named graph per source."""

    def __init__(self, vocabulary: Vocabulary | None = None) -> None:
        self.vocabulary = vocabulary or Vocabulary()
        self.dataset = rdflib.Dataset(default_union=True)
        self._sources: list[str] = []
        self._terms: dict[str, set] = {}  # node id -> the RDF terms it has had in any source

    def add(self, source: str, graph: Graph) -> None:
        """Store ``graph`` as what ``source`` (an absolute IRI) asserts. All of it, or nothing."""
        if source in self._sources:
            raise ValueError(f"source {source!r} was already added")
        name = _checked(source)
        to_rdf(graph, self.vocabulary, edge_scope=source)  # raises before the dataset changes
        to_rdf(graph, self.vocabulary, into=self.dataset.graph(name), edge_scope=source)
        self._sources.append(source)
        for node in graph.nodes():
            self._terms.setdefault(node.id, set()).add(self.vocabulary.node_term(node))

    def sources(self) -> list[str]:
        return list(self._sources)

    def _asserting(self, triples: list) -> list[str]:
        """The sources that hold any of these triples."""
        return [source for source in self._sources
                if any(triple in self.dataset.graph(URIRef(source)) for triple in triples)]

    def _nodes(self, id: str) -> set:
        """A node's terms: those it was added with (it may have chosen an IRI), else the default."""
        return self._terms.get(id) or {self.vocabulary._identity(id, self.vocabulary.base)}

    def edge_sources(self, source_id: str, relation: str, target_id: str) -> list[str]:
        """Which sources assert this relationship."""
        predicate = self.vocabulary.relation_iri(relation)
        return self._asserting([(subject, predicate, target)
                                for subject in self._nodes(source_id) for target in self._nodes(target_id)])

    def property_sources(self, node_id: str, key: str, value: object) -> list[str]:
        """Which sources assert that this node's property has exactly this value."""
        predicate, literal = self.vocabulary.property_iri(key), Literal(plain(value))
        return self._asserting([(subject, predicate, literal) for subject in self._nodes(node_id)])

    def run(self, pattern: Pattern, source: str | None = None) -> list:
        """Query one source, or the union of all of them."""
        if source is None:
            return run_sparql(pattern, self.dataset, self.vocabulary)
        if source not in self._sources:
            raise KeyError(source)
        return run_sparql(pattern, self.dataset.graph(URIRef(source)), self.vocabulary)

    def serialize(self) -> str:
        """TriG, one block per source."""
        return self.dataset.serialize(format="trig")
