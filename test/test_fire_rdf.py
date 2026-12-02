"""Property graph <-> RDF, Turtle and JSON-LD."""

import random
from datetime import date, datetime
from decimal import Decimal

import pytest
import rdflib
import rdflib.namespace as ns
from rdflib import Literal, URIRef

from conftest import make_movies, make_shop, make_social
from random_queries import random_graph
from volve.fire import Graph
from volve.fire.rdf import NODE, Vocabulary, dumps, from_rdf, loads, to_rdf

FORMATS = ["turtle", "json-ld"]


def kitchen_sink() -> Graph:
    g = Graph()
    g.add_node("alice smith/1", ["Person", "Site Admin"], {
        "name": 'Alice "A" O\'Neil\n<>{}', "age": 34, "score": 2.5, "exact": Decimal("2.50"), "active": True,
        "born": date(1992, 3, 4), "seen": datetime(2026, 1, 2, 3, 4, 5), "unicode": "naïve ☃", "empty": "",
        "key with space": 1,
    })
    g.add_node("http://example.org/bob", "http://xmlns.com/foaf/0.1/Person")
    g.add_node("lonely")  # no labels, properties or edges
    g.add_node("chosen", iri="http://example.org/people/carol")
    g.add_edge("alice smith/1", "KNOWS", "http://example.org/bob", {"since": 2020}, id="k 1")
    g.add_edge("alice smith/1", "KNOWS", "http://example.org/bob", {"since": 2021})  # parallel
    g.add_edge("chosen", "KNOWS", "chosen")
    g.add_edge("chosen", "name", "lonely")  # a relation sharing a name with a property
    return g


@pytest.mark.parametrize("format", FORMATS)
@pytest.mark.parametrize("make", [kitchen_sink, make_social, make_movies, make_shop])
def test_round_trip(make, format):
    graph = make()
    assert loads(dumps(graph, format), format) == graph


@pytest.mark.parametrize("format", FORMATS)
@pytest.mark.parametrize("seed", range(40))
def test_random_round_trip(seed, format):
    graph = random_graph(random.Random(seed))
    assert loads(dumps(graph, format), format) == graph


def test_values_keep_their_types():
    graph = loads(dumps(kitchen_sink()))
    properties = graph.node("alice smith/1").properties
    assert {key: type(value) for key, value in properties.items()} == {
        "name": str, "age": int, "score": float, "exact": Decimal, "active": bool, "born": date,
        "seen": datetime, "unicode": str, "empty": str, "key with space": int}


def test_edges_are_plain_triples_plus_a_statement():
    g = Graph()
    g.add_node("a", "Person")
    g.add_node("b", "Person")
    g.add_edge("a", "KNOWS", "b", {"since": 2020}, id="k1")
    rdf = to_rdf(g)
    a, b = URIRef("urn:volve:node:a"), URIRef("urn:volve:node:b")
    knows, statement = URIRef("urn:volve:vocab:KNOWS"), URIRef("urn:volve:edge:k1")
    assert (a, knows, b) in rdf
    assert (a, ns.RDF.type, URIRef("urn:volve:vocab:Person")) in rdf
    assert (a, ns.RDF.type, NODE) in rdf
    assert set(rdf.predicate_objects(statement)) == {
        (ns.RDF.type, ns.RDF.Statement), (ns.RDF.subject, a), (ns.RDF.predicate, knows), (ns.RDF.object, b),
        (URIRef("urn:volve:vocab:since"), Literal(2020))}


def test_vocabulary_maps_names_to_existing_ontologies():
    vocabulary = Vocabulary(base="http://example.org/id/", labels={"Person": str(ns.FOAF.Person)},
                            relations={"KNOWS": str(ns.FOAF.knows)}, properties={"name": str(ns.FOAF.name)})
    g = Graph()
    g.add_node("a", "Person", {"name": "A"})
    g.add_node("b", "Person")
    g.add_edge("a", "KNOWS", "b")
    rdf = to_rdf(g, vocabulary)
    assert (URIRef("http://example.org/id/a"), ns.FOAF.knows, URIRef("http://example.org/id/b")) in rdf
    assert (URIRef("http://example.org/id/a"), ns.FOAF.name, Literal("A")) in rdf
    assert from_rdf(rdf, vocabulary) == g


FOAF_TURTLE = """
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix ex: <http://example.org/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
ex:alice a foaf:Person ; foaf:name "Alice" ; foaf:knows ex:bob, [ foaf:name "Anon" ] ; foaf:age "30"^^xsd:int .
ex:bob a foaf:Person ; foaf:name "Bob"^^xsd:string .
"""


def test_importing_rdf_that_volve_did_not_write():
    vocabulary = Vocabulary(labels={"Person": str(ns.FOAF.Person)}, relations={"knows": str(ns.FOAF.knows)},
                            properties={"name": str(ns.FOAF.name), "age": str(ns.FOAF.age)})
    graph = loads(FOAF_TURTLE, vocabulary=vocabulary)
    alice = graph.node("http://example.org/alice")
    assert alice.labels == {"Person"} and alice["name"] == "Alice" and alice["age"] == 30
    assert len(graph.outgoing(alice.id, "knows")) == 2
    assert [n.id.startswith("_:") for n in graph.nodes()].count(True) == 1
    assert from_rdf(to_rdf(graph, vocabulary), vocabulary) == graph


def test_unmapped_iris_become_full_names():
    graph = loads(FOAF_TURTLE)
    assert "http://xmlns.com/foaf/0.1/Person" in graph.node("http://example.org/alice").labels


@pytest.mark.parametrize("turtle, message", [
    ('<urn:a> <urn:p> "x", "y" .', "multi-valued"),
    ('<urn:a> <urn:p> "x"@en .', "language-tagged"),
    ('<urn:a> <urn:p> "x"^^<http://www.w3.org/2001/XMLSchema#integer> .', "ill-typed"),
    ('<urn:a> <urn:p> "P1D"^^<http://www.w3.org/2001/XMLSchema#duration> .', "unsupported datatype"),
    ('<urn:a> <urn:p> "2026-01-01T00:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .', "timezone"),
    ('<ex:a> <urn:p> "x" .', "no node id"),
    ('@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> . <urn:a> <urn:k> <urn:b> . '
     '<urn:s> a rdf:Statement ; rdf:subject <urn:a> ; rdf:predicate <urn:k> ; rdf:object <urn:b> ; '
     '<urn:source> <urn:a> .', "links to a resource"),
])
@pytest.mark.filterwarnings("ignore::UserWarning")
def test_import_refuses_what_it_cannot_represent(turtle, message):
    with pytest.raises(ValueError, match=message):
        loads(turtle)


def test_a_statement_about_an_unasserted_triple_creates_no_edge():
    turtle = """
    @prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
    <urn:a> <urn:p> "x" . <urn:b> <urn:p> "y" .
    <urn:claim> a rdf:Statement ; rdf:subject <urn:a> ; rdf:predicate <urn:knows> ; rdf:object <urn:b> .
    """
    with pytest.warns(UserWarning, match="not asserted"):
        graph = loads(turtle)
    assert graph.edges() == []


def test_reserved_names_are_refused():
    g = Graph()
    g.add_node("a", properties={str(ns.RDF.type): "x"})
    with pytest.raises(ValueError, match="reserves"):
        to_rdf(g)


def test_two_nodes_cannot_share_an_iri():
    g = Graph()
    g.add_node("a", iri="urn:same")
    g.add_node("b", iri="urn:same")
    with pytest.raises(ValueError, match="two nodes"):
        to_rdf(g)


def test_unsafe_iris_are_refused():
    with pytest.raises(ValueError):
        Vocabulary(labels={"x": "urn:a> <urn:b"})
    g = Graph()
    g.add_node("a", iri="not an iri")
    with pytest.raises(ValueError):
        to_rdf(g)


def test_ambiguous_mapping_is_refused():
    with pytest.raises(ValueError, match="ambiguous"):
        Vocabulary(labels={"a": "urn:x", "b": "urn:x"})


def test_boolean_integer_and_string_stay_distinct():
    g = Graph()
    g.add_node("a", properties={"x": 1, "y": True, "z": "1"})
    rdf = to_rdf(g)
    assert {o.datatype for o in rdf.objects() if isinstance(o, rdflib.Literal)} == {ns.XSD.integer, ns.XSD.boolean, None}
    assert from_rdf(rdf) == g
