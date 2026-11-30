"""EXPERIMENTAL features: named-graph provenance. SHACL is in test_fire_shacl.py."""

import sys

import pytest
import rdflib

from volve.fire import Graph, Label, count
from volve.fire.experimental.provenance import Provenance
from volve.fire.experimental.shacl import validate

HR, CRM = "http://example.org/source/hr", "http://example.org/source/crm"


def source(edges, ages=()) -> Graph:
    g = Graph()
    ages = dict(ages)
    for name in sorted({n for edge in edges for n in edge}):
        g.add_node(name, "Person", {"name": name, "age": ages.get(name)})
    for a, b in edges:
        g.add_edge(a, "KNOWS", b)  # both sources generate the edge ids e1, e2, ...
    return g


@pytest.fixture
def store() -> Provenance:
    store = Provenance()
    store.add(HR, source([("ann", "bo")], {"ann": 30}))
    store.add(CRM, source([("ann", "bo"), ("bo", "cy")]))
    return store


def two_hops():
    Person = Label("Person")
    a, b, c = Person(), Person(), Person()
    return a['KNOWS':](b)['KNOWS':](c)[a['name'], c['name']]


def test_which_source_asserted_a_fact(store):
    assert store.edge_sources("ann", "KNOWS", "bo") == [HR, CRM]
    assert store.edge_sources("bo", "KNOWS", "cy") == [CRM]
    assert store.edge_sources("cy", "KNOWS", "ann") == []
    assert store.property_sources("ann", "age", 30) == [HR]
    assert store.property_sources("ann", "name", "ann") == [HR, CRM]


def test_queries_run_per_source_or_over_the_union(store):
    assert store.run(two_hops(), HR) == []
    assert store.run(two_hops(), CRM) == [("ann", "cy")]
    # ann->bo is asserted by two sources, so the union holds two such edges.
    assert store.run(two_hops()) == [("ann", "cy"), ("ann", "cy")]
    assert store.run(two_hops().distinct()) == [("ann", "cy")]


def test_conflicting_sources_raise_in_the_union_only(store):
    store.add("urn:source:other", source([("ann", "bo")], {"ann": 99}))
    Person = Label("Person")
    p = Person[{'name': 'ann'}]
    with pytest.raises(ValueError, match="multi-valued"):
        store.run(p[p['age']])
    assert store.run(p[p['age']], HR) == [(30,)]


def test_the_dataset_serialises_with_one_graph_per_source(store):
    parsed = rdflib.Dataset()
    parsed.parse(data=store.serialize(), format="trig")
    names = {str(g.identifier) for g in parsed.graphs() if len(g)}
    assert {HR, CRM} <= names


def test_a_source_cannot_be_added_twice(store):
    with pytest.raises(ValueError):
        store.add(HR, Graph())
    with pytest.raises(KeyError):
        store.run(two_hops(), "urn:source:unknown")
    p = Label("Person")()
    assert store.run(p[count()], HR) == [(2,)]


def test_shacl_without_pyshacl_says_how_to_install_it(monkeypatch):
    monkeypatch.setitem(sys.modules, "pyshacl", None)  # makes `import pyshacl` fail
    with pytest.raises(ImportError, match=r"volve\[shacl\]"):
        validate(Graph(), "")
