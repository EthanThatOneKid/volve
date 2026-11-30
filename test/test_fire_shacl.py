"""EXPERIMENTAL: SHACL validation through pySHACL (skipped without the `shacl` extra)."""

import pytest

from volve.fire import Graph
from volve.fire.experimental.shacl import validate
from volve.fire.rdf import to_rdf

pytest.importorskip("pyshacl")

PREFIXES = """
@prefix sh: <http://www.w3.org/ns/shacl#> . @prefix v: <urn:volve:vocab:> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
"""

PEOPLE = PREFIXES + """
<urn:shape:Person> a sh:NodeShape ; sh:targetClass v:Person ;
  sh:property [ sh:path v:name ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:string ] ,
              [ sh:path v:age ; sh:datatype xsd:integer ; sh:minInclusive 0 ] ,
              [ sh:path v:KNOWS ; sh:class v:Person ; sh:maxCount 1 ] .
"""


def short(report):
    return {(str(v.focus).rsplit(":", 1)[1], v.constraint) for v in report.violations}


def test_conforming_data():
    g = Graph()
    g.add_node("ann", "Person", {"name": "Ann", "age": 30})
    report = validate(g, PEOPLE)
    assert report.conforms and report.violations == ()


def test_each_constraint_reports_a_violation():
    g = Graph()
    g.add_node("ann", "Person", {"age": "thirty"})
    g.add_node("bo", "Person", {"name": "bo", "age": -1})
    g.add_node("rock")
    g.add_edge("bo", "KNOWS", "ann")
    g.add_edge("bo", "KNOWS", "rock")
    report = validate(g, PEOPLE)
    assert not report.conforms
    assert {("ann", "MinCount"), ("ann", "Datatype"), ("bo", "MinInclusive"), ("bo", "MaxCount"),
            ("bo", "Class")} <= short(report)
    assert {v.severity for v in report.violations} == {"Violation"} and "Conforms: False" in report.text


def test_edge_properties_can_be_validated_through_their_statements():
    shapes = PREFIXES + """
    <urn:shape:Knows> a sh:NodeShape ; sh:targetClass rdf:Statement ;
      sh:property [ sh:path v:since ; sh:minCount 1 ; sh:datatype xsd:integer ] .
    """
    g = Graph()
    g.add_node("ann")
    g.add_edge("ann", "KNOWS", "ann", {"since": 2020}, id="good")
    g.add_edge("ann", "KNOWS", "ann", id="bad")
    assert short(validate(g, shapes)) == {("bad", "MinCount")}


def test_rdf_graphs_and_parsed_shapes_are_accepted():
    import rdflib

    g = Graph()
    g.add_node("ann", "Person")
    shapes = rdflib.Graph().parse(data=PEOPLE, format="turtle")
    assert short(validate(to_rdf(g), shapes)) == {("ann", "MinCount")}


def test_a_shape_that_matches_nothing_passes_as_the_standard_says():
    g = Graph()
    g.add_node("rock")
    assert validate(g, PEOPLE).conforms
