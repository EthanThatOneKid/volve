"""The examples run, and every backend agrees on the queries in examples/friends.py.

The Neo4j test uses the disposable database described in test_fire_cypher.py.
"""

import pathlib
import runpy

import pytest

from test_fire_cypher import driver, session  # noqa: F401 - pytest fixtures
from volve.fire.cypher import load, run_cypher
from volve.fire.sparql import run_sparql

EXAMPLES = pathlib.Path(__file__).resolve().parent.parent / "examples"
QUERIES = ("two_hops", "three_hops")


def run_example(name: str) -> dict:
    return runpy.run_path(str(EXAMPLES / name))


def test_friends_prints_the_expected_rows(capsys):
    run_example("friends.py")
    output = capsys.readouterr().out
    assert output.count("'friendsOfAFriend': ['Carol', 'Dave', 'Bob', 'Erin']") == 2  # memory and SPARQL
    assert "{'name': 'Erin', 'age': 52}" in output
    assert "MATCH (n0:`User`)" in output


@pytest.mark.parametrize("name", QUERIES)
def test_friends_agrees_over_sparql(name):
    example = run_example("friends.py")
    rows = example[name]()
    assert rows and run_sparql(example[name], example["rdf"]) == rows


def test_friends_agrees_on_neo4j(session):  # noqa: F811 - the fixture imported above
    example = run_example("friends.py")
    load(example["g"], session)
    for name in QUERIES:
        assert run_cypher(example[name], session) == example[name](), name


def test_nest_runs(capsys):
    run_example("nest.py")
    assert "[[3, 6, 9], [12, 15, 18], [21, 24, 27]]" in capsys.readouterr().out
