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
from ..pattern import Pattern
from ..rdf import Vocabulary, _checked, to_rdf
from ..sparql import run_sparql


class Provenance:
    """A dataset holding one named graph per source."""

    def __init__(self, vocabulary: Vocabulary | None = None) -> None:
        self.vocabulary = vocabulary or Vocabulary()
        self.dataset = rdflib.Dataset(default_union=True)
        self._sources: list[str] = []

    def add(self, source: str, graph: Graph) -> None:
        """Store ``graph`` as what ``source`` (an absolute IRI) asserts."""
        if source in self._sources:
            raise ValueError(f"source {source!r} was already added")
        named = self.dataset.graph(_checked(source))
        to_rdf(graph, self.vocabulary, into=named, edge_scope=source)
        self._sources.append(source)

    def sources(self) -> list[str]:
        return list(self._sources)

    def _asserting(self, triple: tuple) -> list[str]:
        return [source for source in self._sources if triple in self.dataset.graph(URIRef(source))]

    def _node(self, id: str):
        return self.vocabulary._identity(id, self.vocabulary.base)

    def edge_sources(self, source_id: str, relation: str, target_id: str) -> list[str]:
        """Which sources assert this relationship."""
        return self._asserting(
            (self._node(source_id), self.vocabulary.relation_iri(relation), self._node(target_id)))

    def property_sources(self, node_id: str, key: str, value: object) -> list[str]:
        """Which sources assert that this node's property has exactly this value."""
        return self._asserting((self._node(node_id), self.vocabulary.property_iri(key), Literal(value)))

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
