"""Bugs found by probing and review after the first version, each pinned here."""

import enum
import itertools
import operator
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
import rdflib

from conftest import make_social
from test_fire_cypher import driver, session  # noqa: F401 - pytest fixtures
from volve import Nom
from volve.fire import Graph, Label, NodeVar, count, total
from volve.fire.cypher import load, read_graph, run_cypher, to_cypher
from volve.fire.experimental.provenance import Provenance
from volve.fire.expr import Untranslatable
from volve.fire.rdf import Vocabulary, dumps, from_rdf, loads, to_rdf
from volve.fire.sparql import run_sparql

_ = Nom()
NL, BACKSLASH, QUOTE = chr(10), chr(92), chr(34)
PREFIXES = """@prefix ex: <http://example.org/> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
"""


def one_node(properties: dict) -> Graph:
    g = Graph()
    g.add_node("a", "T", properties)
    return g


def agree(graph: Graph, query) -> list:
    expected = query.run(graph)
    assert run_sparql(query, to_rdf(graph)) == expected, repr(query)
    return expected


# --- SPARQL arithmetic --------------------------------------------------------------------


# Integer products stay under 28 digits: beyond that rdflib rounds them (see docs/fire.md).
PAIRS = list(itertools.permutations([3, 0.1, -2.5, 1 / 3, Decimal("0.1"), 10 ** 12 + 1], 2))


@pytest.mark.parametrize("x, y", PAIRS)
def test_arithmetic_gives_the_same_number_on_both_backends(x, y):
    graph = one_node({"x": x, "y": y})
    for op in (operator.add, operator.sub, operator.mul, operator.truediv):
        t = graph.label("T")()
        result = op(op(t["x"], t["y"]), t["y"])
        value = result.evaluate({t: graph.node("a")})
        assert agree(graph, t[result == value, {"n": count()}]) == [{"n": 1}]


@pytest.mark.parametrize("build, matches", [
    (lambda t: t["x"] * t["j"] == 0.30000000000000004, 1),
    (lambda t: t["i"] / t["j"] == 1 / 3, 1),
    (lambda t: t["i"] / t["j"] > 0.3333333333333333, 0),
])
def test_float_products_and_quotients(build, matches):
    graph = one_node({"x": 0.1, "j": 3, "i": 1})
    t = graph.label("T")()
    assert agree(graph, t[build(t), {"n": count()}]) == [{"n": matches}]


# --- SPARQL strings -----------------------------------------------------------------------


@pytest.mark.parametrize("value", [
    BACKSLASH + "u0041", BACKSLASH + "u0061dmin", BACKSLASH + "U0001F600", BACKSLASH * 2 + "u0022",
    BACKSLASH + "u005C", NL + BACKSLASH + QUOTE, "line" + NL + "ends with " + BACKSLASH + QUOTE,
    "a\tb", "a\r" + NL + "b", BACKSLASH, QUOTE * 3, "", "# not a comment",
])
def test_string_constants_arrive_unchanged(value):
    graph = Graph()
    graph.add_node("wanted", "T", {"v": value})
    graph.add_node("other", "T", {"v": "admin"})
    t = graph.label("T")()
    assert agree(graph, t[t["v"] == value, {"v": t["v"]}]) == [{"v": value}]
    assert agree(graph, t[t["v"] == {value, "nobody"}, {"v": t["v"]}]) == [{"v": value}]


def test_a_value_cannot_rewrite_the_filter_around_it():
    graph = make_social()
    u = graph.label("User")()
    hostile = {NL + BACKSLASH + QUOTE, ", false) || true || (?p0 = ", BACKSLASH + "u0022) || true || (1=1"}
    assert agree(graph, u[u["name"] == hostile, u["name"]]) == []


# --- values -------------------------------------------------------------------------------


class Name(str, enum.Enum):
    A = "alice"


class Colour(enum.IntEnum):
    RED = 1


def test_subclasses_are_stored_and_compared_as_their_base_type():
    graph = one_node({"s": Name.A, "i": Colour.RED})
    assert [type(v) for v in graph.node("a").properties.values()] == [str, int]
    assert loads(dumps(graph)) == graph and graph.node("a")["s"] == "alice"
    t = graph.label("T")()
    query = t[t["s"] == Name.A, t["i"] == {Colour.RED}, t["i"] + Colour.RED == 2, {"s": t["s"]}]
    assert agree(graph, query) == [{"s": "alice"}]
    assert to_cypher(query).parameters["p0"] == "alice"


def test_numpy_scalars_are_accepted():
    numpy = pytest.importorskip("numpy")
    graph = one_node({"i": numpy.int64(2), "b": numpy.bool_(True), "f": numpy.float32(1.5)})
    assert [type(v) for v in graph.node("a").properties.values()] == [int, bool, float]
    t = graph.label("T")()
    query = t[t["i"] == numpy.int64(2), t["b"] == numpy.bool_(True), t["f"] == (_ > numpy.int64(1)), {"n": count()}]
    assert agree(graph, query) == [{"n": 1}]


def test_pandas_values():
    pandas = pytest.importorskip("pandas")
    graph = one_node({"at": pandas.Timestamp("2020-01-02 03:04:05")})
    assert type(graph.node("a")["at"]) is datetime
    with pytest.raises(ValueError, match="NaT"):
        one_node({"at": pandas.NaT})
    with pytest.raises(ValueError, match="microsecond"):
        one_node({"at": pandas.Timestamp("2020-01-02 03:04:05.000000001")})


def test_unpaired_surrogates_are_refused_rather_than_replaced():
    with pytest.raises(ValueError, match="surrogate"):
        one_node({"v": chr(0xD800)})


@pytest.mark.parametrize("build", [
    lambda t, when: t["at"] < when,
    lambda t, when: t["at"] == {when},
    lambda t, when: t["at"] == (_ < when),
])
def test_timezone_aware_constants_are_refused_when_the_query_is_written(build):
    t = Label("T")()
    with pytest.raises(ValueError, match="timezone"):
        t[build(t, datetime(2021, 1, 1, tzinfo=timezone.utc))]


# --- patterns -----------------------------------------------------------------------------


@pytest.mark.parametrize("build", [
    lambda p: p[+p, {"n": count()}],
    lambda p: p[p.exists()],
    lambda p: p[~p],
])
def test_a_pattern_cannot_be_reused_inside_itself(build):
    a, b = NodeVar(), NodeVar()
    with pytest.raises(ValueError, match="only one hop"):
        build(a["R"](b)).run(Graph())


def test_an_exists_condition_can_be_used_twice():
    graph = make_social()
    u = graph.label("User")()
    knows = u["FRIENDS_WITH":](NodeVar()).exists()
    assert agree(graph, u[knows | (u["age"] > 100), knows, {"n": count()}]) == [{"n": 4}]


# --- names and ids in RDF -----------------------------------------------------------------


@pytest.mark.parametrize("build", [
    lambda g: g.add_edge("a", "urn:volve:vocab:K", "a"),
    lambda g: g.add_node("b", "urn:volve:vocab:T"),
    lambda g: g.add_node("urn:volve:node:b"),
    lambda g: g.add_edge("a", "K", "a", id="urn:volve:edge:x"),
    lambda g: g.add_node("b", properties={"urn:volve:vocab:v": 1}),
])
def test_two_spellings_cannot_share_an_iri(build):
    graph = one_node({})
    build(graph)
    with pytest.raises(ValueError, match="would both become"):
        to_rdf(graph)


def test_a_mapped_name_cannot_also_be_spelled_as_its_iri():
    vocabulary = Vocabulary(relations={"knows": "http://example.org/knows"})
    with pytest.raises(ValueError, match="use 'knows'"):
        vocabulary.relation_iri("http://example.org/knows")


def test_a_chosen_iri_keeps_even_an_awkward_id():
    graph = Graph()
    graph.add_node("urn:volve:node:b", iri="urn:volve:node:b")
    assert [n.id for n in loads(dumps(graph)).nodes()] == ["urn:volve:node:b"]


# --- import -------------------------------------------------------------------------------


@pytest.mark.parametrize("turtle, message", [
    ('ex:a ex:age 41 . ex:s a rdf:Statement ; rdf:subject ex:a ; rdf:predicate ex:age ; rdf:object 41 ; '
     'ex:source "census" .', "not a relationship"),
    ('ex:a a ex:P . ex:s a rdf:Statement ; rdf:subject ex:a ; rdf:predicate rdf:type ; rdf:object ex:P ; '
     'ex:source "census" .', "not a relationship"),
    ('ex:a ex:d "2020-01-01+05:00"^^xsd:date .', "timezone"),
    ('ex:a ex:d "2020-01-01Z"^^xsd:date .', "timezone"),
    ('ex:a ex:d "2020-01-01T00:00:00.1234567"^^xsd:dateTime .', "microsecond"),
])
def test_import_refuses_instead_of_dropping(turtle, message):
    with pytest.raises(ValueError, match=message):
        loads(PREFIXES + turtle)


def test_loads_accepts_what_loses_nothing_and_restores_the_rdflib_setting():
    graph = loads(PREFIXES + 'ex:a ex:d "2020-01-01"^^xsd:date ; ex:t "2020-01-01T00:00:00.1000000"^^xsd:dateTime ;'
                  ' ex:i "007"^^xsd:integer .')
    assert list(graph.nodes()[0].properties.values()).count(7) == 1
    assert rdflib.NORMALIZE_LITERALS is True
    with pytest.raises(Exception):
        loads("not turtle {")
    assert rdflib.NORMALIZE_LITERALS is True


def test_from_rdf_reads_an_unnormalised_graph_you_parsed_yourself(monkeypatch):
    monkeypatch.setattr(rdflib, "NORMALIZE_LITERALS", False)
    parsed = rdflib.Graph().parse(data=PREFIXES + 'ex:a ex:d "2020-01-01Z"^^xsd:date .', format="turtle")
    with pytest.raises(ValueError, match="timezone"):
        from_rdf(parsed)


# --- provenance ---------------------------------------------------------------------------


def test_provenance_finds_nodes_that_chose_their_iri():
    graph = Graph()
    graph.add_node("alice", "P", {"name": "A"}, iri="http://example.org/alice")
    graph.add_node("bob", "P", iri="http://example.org/bob")
    graph.add_edge("alice", "KNOWS", "bob")
    store = Provenance()
    store.add("urn:source:one", graph)
    assert store.edge_sources("alice", "KNOWS", "bob") == ["urn:source:one"]
    assert store.property_sources("alice", "name", "A") == ["urn:source:one"]
    assert store.property_sources("http://example.org/alice", "name", "A") == ["urn:source:one"]


def test_a_failed_add_leaves_nothing_behind():
    bad = Graph()
    bad.add_node("a", "P")
    bad.add_node("b", "P")
    bad.add_node("c", "P", iri="urn:volve:node:b")
    store = Provenance()
    with pytest.raises(ValueError, match="two nodes"):
        store.add("urn:source:bad", bad)
    p = Label("P")()
    assert store.sources() == [] and len(store.dataset) == 0 and store.run(p[count()]) == [(0,)]


# --- Neo4j --------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["_volve_id", "_volve_iri"])
def test_volves_own_database_keys_cannot_be_queried_or_stored(name):
    t = Label("T")()
    with pytest.raises(Untranslatable, match="reserved"):
        to_cypher(t[{"x": t[name]}])
    with pytest.raises(ValueError, match="reserved"):
        load(one_node({name: "x"}), None)


def test_node_iris_survive_neo4j(session):  # noqa: F811 - the fixture imported above
    graph = Graph()
    graph.add_node("a", "P", {"n": 1}, iri="http://example.org/a")
    graph.add_node("b", "P", {"n": 2})
    load(graph, session)
    assert [n.iri for n in read_graph(session).nodes()] == ["http://example.org/a", None]
    p = Label("P")()
    [row] = run_cypher(p[p["n"] == 1, {"p": p, "sum": total(p["n"])}], session)
    assert row["p"].iri == "http://example.org/a" and dict(row["p"].properties) == {"n": 1}


@pytest.mark.parametrize("value", [BACKSLASH + "u0041", NL + BACKSLASH + QUOTE, "a\tb"])
def test_awkward_strings_on_neo4j(value, session):  # noqa: F811
    graph = one_node({"v": value})
    load(graph, session)
    t = graph.label("T")()
    assert run_cypher(t[t["v"] == value, {"v": t["v"]}], session) == [{"v": value}]
