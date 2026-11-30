"""Mapping between FIRE property graphs and RDF.

RDF triples cannot carry properties, so every edge is written twice:

* the plain triple ``subject predicate object``, which any RDF tool understands, and
* a standard ``rdf:Statement`` resource describing that triple, which holds the edge's
  identity and properties. Parallel edges are separate statements of one triple.

See docs/fire.md for the alternatives that were considered.

Warning: parsing JSON-LD may fetch remote ``@context`` URLs. Do not load untrusted
JSON-LD where outbound requests matter.
"""

from __future__ import annotations

import re
import threading
import warnings
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import quote, unquote

import rdflib
from rdflib import BNode, Literal, Namespace, URIRef
from rdflib.namespace import RDF, XSD

from .graph import Graph, Node

META = Namespace("urn:volve:meta:")
NODE = META["Node"]  # marks Volve nodes, so that a node with no other triple survives
NODE_ID = META["id"]  # the Volve id of a node whose IRI was chosen explicitly

_FORBIDDEN = r'[^\s<>"{}|^`\\\x00-\x20]*'
_ANY_IRI = re.compile(r"[A-Za-z][A-Za-z0-9+.\-]*:" + _FORBIDDEN)
# Names and ids with these schemes are taken to be IRIs rather than local names.
_NAMED_IRI = re.compile(r"(?:https?|urn|mailto|tag|did|file):" + _FORBIDDEN)

_RESERVED = {RDF.type, RDF.subject, RDF.predicate, RDF.object, RDF.Statement, NODE, NODE_ID}

_DATATYPES = {None, XSD.string, XSD.boolean, XSD.decimal, XSD.double, XSD.float, XSD.date, XSD.dateTime,
              XSD.integer, XSD.long, XSD.int, XSD.short, XSD.byte, XSD.nonNegativeInteger, XSD.positiveInteger,
              XSD.nonPositiveInteger, XSD.negativeInteger, XSD.unsignedLong, XSD.unsignedInt, XSD.unsignedShort,
              XSD.unsignedByte}

# Parts of a lexical form that rdflib's Python values cannot hold.
_DATE_TIMEZONE = re.compile(r"(?:Z|[+-]\d\d:\d\d)\s*$")
_TOO_PRECISE = re.compile(r"\.\d{6}\d*[1-9]")
_PARSING = threading.Lock()  # `loads` changes an rdflib setting while it parses


def _checked(iri: str) -> URIRef:
    if not _ANY_IRI.fullmatch(iri):
        raise ValueError(f"not a usable absolute IRI: {iri!r}")
    return URIRef(iri)


@dataclass(frozen=True)
class Vocabulary:
    """How Volve names become IRIs.

    A name listed in ``labels``, ``relations`` or ``properties`` uses that IRI. A name
    that already is an IRI (http, https, urn, mailto, tag, did, file) is used as is.
    Anything else is percent-encoded and appended to ``vocab`` (``base`` for node ids,
    ``edges`` for edge ids).

    Two names never share an IRI: a name or id that would be read back as a different one
    (``urn:volve:vocab:K`` for ``K``, say) is refused.
    """

    base: str = "urn:volve:node:"
    edges: str = "urn:volve:edge:"
    vocab: str = "urn:volve:vocab:"
    labels: Mapping[str, str] = field(default_factory=dict)
    relations: Mapping[str, str] = field(default_factory=dict)
    properties: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for prefix in (self.base, self.edges, self.vocab):
            _checked(prefix)
        for mapping in (self.labels, self.relations, self.properties):
            if len(set(mapping.values())) != len(mapping):
                raise ValueError("two names are mapped to the same IRI, so import would be ambiguous")
            for iri in mapping.values():
                _checked(iri)

    # names -> IRIs

    def _iri(self, name: str, mapping: Mapping[str, str]) -> URIRef:
        if name in mapping:
            return URIRef(mapping[name])
        if _NAMED_IRI.fullmatch(name):
            return URIRef(name)
        return URIRef(self.vocab + quote(name, safe=""))

    def _read(self, term: URIRef, mapping: Mapping[str, str]) -> str:
        """The name that import gives this IRI."""
        for name, iri in mapping.items():
            if URIRef(iri) == term:
                return name
        return unquote(term[len(self.vocab):]) if term.startswith(self.vocab) else str(term)

    def _term(self, name: str, mapping: Mapping[str, str]) -> URIRef:
        term = self._iri(name, mapping)
        if term in _RESERVED:
            raise ValueError(f"{name!r} maps to {term}, which Volve reserves")
        other = self._read(term, mapping)
        if other != name:
            raise ValueError(f"the names {name!r} and {other!r} would both become {term}; use {other!r}")
        return term

    def label_iri(self, name: str) -> URIRef:
        return self._term(name, self.labels)

    def relation_iri(self, name: str) -> URIRef:
        return self._term(name, self.relations)

    def property_iri(self, name: str) -> URIRef:
        return self._term(name, self.properties)

    # IRIs -> names

    def _name(self, term: URIRef, mapping: Mapping[str, str]) -> str:
        name = self._read(term, mapping)
        if self._iri(name, mapping) != term:
            raise ValueError(f"{term} has no name that maps back to it; add it to the Vocabulary")
        self._term(name, mapping)  # refuses reserved IRIs
        return name

    def label_name(self, term: URIRef) -> str:
        return self._name(term, self.labels)

    def relation_name(self, term: URIRef) -> str:
        return self._name(term, self.relations)

    def property_name(self, term: URIRef) -> str:
        return self._name(term, self.properties)

    # nodes and edges

    @staticmethod
    def _identity(id: str, prefix: str):
        if id.startswith("_:"):
            return BNode(id[2:])
        return URIRef(id) if _NAMED_IRI.fullmatch(id) else URIRef(prefix + quote(id, safe=""))

    def _own_term(self, what: str, id: str, prefix: str):
        """The term for an id, refusing an id that would be read back as another."""
        term = self._identity(id, prefix)
        other = self._id(term, prefix)
        if other != id:
            raise ValueError(f"the {what} ids {id!r} and {other!r} would both become {term}; use {other!r}")
        return term

    def node_term(self, node: Node):
        return _checked(node.iri) if node.iri else self._own_term("node", node.id, self.base)

    def edge_term(self, id: str, scope: str | None = None):
        if scope is not None:
            return URIRef(f"{self.edges}{quote(scope, safe='')}/{quote(id, safe='')}")
        return self._own_term("edge", id, self.edges)

    def _id(self, term, prefix: str) -> str:
        if isinstance(term, BNode):
            return f"_:{term}"
        return unquote(term[len(prefix):]) if term.startswith(prefix) else str(term)

    def node_id(self, term) -> str:
        id = self._id(term, self.base)
        if self._identity(id, self.base) != term:
            raise ValueError(f"{term} has no node id that maps back to it; use an http, https or urn IRI")
        return id

    def edge_id(self, term) -> str:
        return self._id(term, self.edges)


def to_rdf(graph: Graph, vocabulary: Vocabulary | None = None, *, into: rdflib.Graph | None = None,
           edge_scope: str | None = None) -> rdflib.Graph:
    """Write ``graph`` as RDF. ``edge_scope`` keeps edge IRIs from different sources apart."""
    vocabulary = vocabulary or Vocabulary()
    out = rdflib.Graph() if into is None else into
    for prefix, namespace in [("volve", META), ("v", vocabulary.vocab), ("n", vocabulary.base),
                              ("e", vocabulary.edges)]:
        out.bind(prefix, URIRef(str(namespace)), override=False)

    terms: dict[str, object] = {}
    used: set = set()
    for node in graph.nodes():
        term = vocabulary.node_term(node)
        if term in used:
            raise ValueError(f"two nodes map to {term}")
        used.add(term)
        terms[node.id] = term
        out.add((term, RDF.type, NODE))
        default = vocabulary._identity(node.id, vocabulary.base)
        if term != default or vocabulary._id(term, vocabulary.base) != node.id:
            out.add((term, NODE_ID, Literal(node.id)))
        for label in sorted(node.labels):
            out.add((term, RDF.type, vocabulary.label_iri(label)))
        for key, value in node.properties.items():
            out.add((term, vocabulary.property_iri(key), Literal(value)))

    for edge in graph.edges():
        statement = vocabulary.edge_term(edge.id, edge_scope)
        if statement in used:
            raise ValueError(f"edge {edge.id!r} maps to {statement}, which is already in use")
        used.add(statement)
        subject, predicate, target = terms[edge.source], vocabulary.relation_iri(edge.type), terms[edge.target]
        out.add((subject, predicate, target))
        out.add((statement, RDF.type, RDF.Statement))
        out.add((statement, RDF.subject, subject))
        out.add((statement, RDF.predicate, predicate))
        out.add((statement, RDF.object, target))
        for key, value in edge.properties.items():
            out.add((statement, vocabulary.property_iri(key), Literal(value)))
    return out


def scalar(literal: Literal):
    """The Python value of a literal, refusing anything that would lose information."""
    if literal.language:
        raise ValueError(f"language-tagged literals are not supported yet: {literal.n3()}")
    if literal.datatype not in _DATATYPES:
        raise ValueError(f"unsupported datatype: {literal.datatype}")
    if literal.datatype in (None, XSD.string):
        return str(literal)
    if literal.datatype == XSD.date and _DATE_TIMEZONE.search(literal):
        raise ValueError(f"dates with a timezone are not supported: {literal.n3()}")
    if literal.datatype == XSD.dateTime and _TOO_PRECISE.search(literal):
        raise ValueError(f"datetimes finer than a microsecond are not supported: {literal.n3()}")
    value = literal.toPython()
    if literal.ill_typed or isinstance(value, Literal):
        raise ValueError(f"ill-typed literal: {literal.n3()}")
    return value


def _add_property(properties: dict, key: str, value, owner) -> None:
    if key in properties:
        raise ValueError(f"{owner} has several values for {key!r}; multi-valued properties are not supported")
    properties[key] = value


def read_node(source: rdflib.Graph, term, vocabulary: Vocabulary):
    """Return ``(id, labels, properties, iri, relations)`` for one resource."""
    labels, properties, relations = [], {}, []
    explicit = list(source.objects(term, NODE_ID))
    if len(explicit) > 1:
        raise ValueError(f"{term} has several Volve ids")
    id = str(explicit[0]) if explicit else vocabulary.node_id(term)
    for predicate, value in source.predicate_objects(term):
        if predicate == RDF.type:
            if value == NODE:
                continue
            if not isinstance(value, URIRef):
                raise ValueError(f"{term} has a class that is not an IRI")
            labels.append(vocabulary.label_name(value))
        elif predicate == NODE_ID:
            continue
        elif isinstance(value, Literal):
            _add_property(properties, vocabulary.property_name(predicate), scalar(value), term)
        elif predicate in _RESERVED:
            raise ValueError(f"{term} uses {predicate} but is not typed rdf:Statement")
        else:
            relations.append((term, predicate, value))
    return id, sorted(labels), properties, (str(term) if explicit else None), relations


def read_edge_properties(source: rdflib.Graph, statement, vocabulary: Vocabulary) -> dict:
    properties: dict = {}
    for predicate, value in source.predicate_objects(statement):
        if predicate in (RDF.subject, RDF.predicate, RDF.object) or (
                predicate == RDF.type and value == RDF.Statement):
            continue
        if not isinstance(value, Literal):
            raise ValueError(f"statement {statement} links to a resource; edge properties must be literals")
        _add_property(properties, vocabulary.property_name(predicate), scalar(value), statement)
    return properties


def from_rdf(source: rdflib.Graph, vocabulary: Vocabulary | None = None) -> Graph:
    """Read RDF into a property graph.

    Literal-valued triples become properties, resource-valued triples become edges and
    ``rdf:type`` becomes a label. A reified statement adds identity and properties to
    its triple; a statement whose triple is not asserted is skipped with a warning, and
    one about a property or ``rdf:type`` triple is refused.

    rdflib trims a date's timezone and the digits of a time past the sixth while it
    parses. :func:`loads` parses without that, so that both are refused. A graph you
    parsed yourself has already lost them unless ``rdflib.NORMALIZE_LITERALS`` was False.
    """
    vocabulary = vocabulary or Vocabulary()
    statements: dict = {}
    reifications = set(source.subjects(RDF.type, RDF.Statement))
    for statement in sorted(reifications, key=str):
        parts = [list(source.objects(statement, p)) for p in (RDF.subject, RDF.predicate, RDF.object)]
        if any(len(part) != 1 for part in parts):
            raise ValueError(f"statement {statement} needs exactly one subject, predicate and object")
        triple = tuple(part[0] for part in parts)
        if triple not in source:
            warnings.warn(f"statement {statement} describes a triple that is not asserted; skipped", stacklevel=2)
            continue
        subject, predicate, value = triple
        if subject in reifications or predicate in _RESERVED or isinstance(value, Literal):
            raise ValueError(f"statement {statement} annotates a triple that is not a relationship "
                             f"({subject} {predicate} {value}); only relationships can carry statement properties")
        statements.setdefault(triple, []).append(statement)

    resources: set = set()
    for subject, predicate, value in source:
        if subject in reifications:
            continue
        resources.add(subject)
        if predicate != RDF.type and not isinstance(value, Literal):
            if value in reifications:
                raise ValueError(f"{subject} links to a statement; relations to edges are not supported")
            resources.add(value)

    graph = Graph()
    ids: dict = {}
    relations: list = []
    for term in sorted(resources, key=str):
        id, labels, properties, iri, outgoing = read_node(source, term, vocabulary)
        ids[term] = id
        graph.add_node(id, labels, properties, iri=iri)
        relations.extend(outgoing)

    relations.sort(key=lambda triple: tuple(map(str, triple)))
    # Edges with explicit identity first, so generated ids cannot take theirs.
    for described in (True, False):
        for triple in relations:
            if (triple in statements) is not described:
                continue
            subject, predicate, target = triple
            name = vocabulary.relation_name(predicate)
            if not described:
                graph.add_edge(ids[subject], name, ids[target])
            for statement in statements.get(triple, ()):
                graph.add_edge(ids[subject], name, ids[target],
                               read_edge_properties(source, statement, vocabulary),
                               id=vocabulary.edge_id(statement))
    return graph


def dumps(graph: Graph, format: str = "turtle", vocabulary: Vocabulary | None = None) -> str:
    """Serialise to ``"turtle"`` or ``"json-ld"``."""
    return to_rdf(graph, vocabulary).serialize(format=format)


def loads(text: str, format: str = "turtle", vocabulary: Vocabulary | None = None) -> Graph:
    """Parse ``text`` and import it, keeping every literal as it was written."""
    with _PARSING:
        previous = rdflib.NORMALIZE_LITERALS
        rdflib.NORMALIZE_LITERALS = False
        try:
            parsed = rdflib.Graph().parse(data=text, format=format)
        finally:
            rdflib.NORMALIZE_LITERALS = previous
    return from_rdf(parsed, vocabulary)
