"""Volve pattern -> Cypher -> the same results as the in-memory executor.

The translation tests need nothing. The others run on a real Neo4j server and are
skipped unless these are set (and the ``neo4j`` extra is installed)::

    VOLVE_NEO4J_TEST_URI=bolt://localhost:7687  VOLVE_NEO4J_TEST_PASSWORD=...

THE DATABASE IS ERASED. As a guard, the tests refuse to run if it holds any node that
was not written by Volve.
"""

import math
import os
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal

import pytest

from conftest import make_movies, make_shop, make_social
from random_queries import random_case
from test_fire_ideas import totals_query
from volve import Agex, Nom, Pod, o
from volve.fire import Graph, Label, NodeVar, Rel, avg, collect, count, matches, greatest, least, total
from volve.fire.cypher import load, quote, read_graph, run_cypher, to_cypher
from volve.fire.expr import Untranslatable

_ = Nom()


# --- translation, no server ---------------------------------------------------------------


def test_the_query_reads_like_cypher():
    User = Label("User")
    u, f = User(), User()
    query = to_cypher(u['FRIENDS_WITH':](f)[u['name'] == 'Alice', {'friend': f['name']}], exact=False)
    assert query.text == (
        "MATCH (n0:`User`)-[r2:`FRIENDS_WITH`]->(n1:`User`)\n"
        "WHERE n0.`name` = $p0\n"
        "RETURN n1.`name` AS c0")
    assert query.parameters == {"p0": "Alice"}


def test_matches_are_only_sorted_when_the_order_can_show():
    """A plain count must not hold every match in the database's memory."""
    u = Label("User")()
    f = Label("User")()
    pattern = u['R':](f)
    assert "ORDER BY" not in to_cypher(pattern[count()]).text
    assert "ORDER BY volve_key" in to_cypher(pattern[collect(f['name'])]).text
    assert "ORDER BY volve_key" in to_cypher(pattern[u['name'], count()]).text


def test_optional_late_conditions_and_not_exists():
    User = Label("User")
    u, f, g = User(), User(), User()
    text = to_cypher(u[+u['R':](f), f['x'] == None, ~u['S'](g), u['name']], exact=False).text  # noqa: E711
    assert "OPTIONAL MATCH (n0)-[r2:`R`]->(n1:`User`)" in text
    assert "WITH * WHERE n1.`x` IS NULL" in text  # not attached to the OPTIONAL MATCH
    assert "NOT (EXISTS {\n  MATCH (n0)-[" in text


@pytest.mark.parametrize("value", ["' OR true //", '"}) DETACH DELETE n //', "`", "\\u0027"])
def test_values_are_always_parameters(value):
    u = Label("User")()
    query = to_cypher(u[u['name'] == value, u])
    assert value in query.parameters.values()
    if len(value) > 1:
        assert value not in query.text


def test_names_are_quoted():
    assert quote("a`) DETACH DELETE n //") == "`a``) DETACH DELETE n //`"


@pytest.mark.parametrize("name", ["x\\u0060y", "a\\b"])
def test_names_that_neo4j_would_expand_are_refused(name):
    u = Label(name)()
    with pytest.raises(Untranslatable, match="backslash"):
        to_cypher(u[u])


@pytest.mark.parametrize("build, message", [
    (lambda u: u[u['x'] == Decimal("1.5"), u], "Decimal"),
    (lambda u: u[u['x'] == 2 ** 70, u], "64-bit"),
    (lambda u: u[u['x'] == Pod(lambda v: True, "any"), u], "only runs in memory"),
    (lambda u: u[least(u)], "least"),
])
def test_what_cypher_cannot_express_is_refused(build, message):
    with pytest.raises(Untranslatable, match=message):
        to_cypher(build(Label("User")()))


# --- on a real server ---------------------------------------------------------------------


@pytest.fixture(scope="module")
def driver():
    uri = os.environ.get("VOLVE_NEO4J_TEST_URI")
    if not uri:
        pytest.skip("set VOLVE_NEO4J_TEST_URI to a disposable Neo4j database")
    neo4j = pytest.importorskip("neo4j")
    auth = (os.environ.get("VOLVE_NEO4J_TEST_USER", "neo4j"), os.environ["VOLVE_NEO4J_TEST_PASSWORD"])
    # Neo4j warns about labels a query names that no node has, which random queries do.
    with neo4j.GraphDatabase.driver(uri, auth=auth, notifications_min_severity="OFF") as connected:
        connected.verify_connectivity()
        with connected.session() as session:
            foreign = session.run("MATCH (n) WHERE n._volve_id IS NULL RETURN count(n) AS n").single()["n"]
        if foreign:
            pytest.exit(f"refusing to erase a database holding {foreign} nodes Volve did not write", returncode=1)
        yield connected


@pytest.fixture
def session(driver):
    with driver.session() as opened:
        opened.run("MATCH (n) DETACH DELETE n").consume()
        yield opened
        opened.run("MATCH (n) DETACH DELETE n").consume()


def close(left, right) -> bool:
    """Equality, except that sums of floats may differ in the last digits."""
    if isinstance(left, float) and isinstance(right, float):
        return math.isclose(left, right, rel_tol=1e-12, abs_tol=1e-12)
    if isinstance(left, (list, tuple)):
        return type(left) is type(right) and len(left) == len(right) and all(map(close, left, right))
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(close(left[k], right[k]) for k in left)
    return type(left) is type(right) and left == right


def same(pattern, graph, session):
    load(graph, session)
    expected, got = pattern.run(graph), run_cypher(pattern, session)
    assert close(expected, got), f"memory {expected}\nneo4j  {got}\n{to_cypher(pattern)}"
    return expected


def hops(graph, length):
    User = graph.label("User")
    people = [User[{'name': 'Alice'}]]
    pattern = None
    for _hop in range(length):
        people.append(User())
        step = people[-2]['FRIENDS_WITH'](people[-1])
        pattern = step if pattern is None else pattern & step
    return pattern[people[-1] != people[0], {'from': people[0]['name'], 'to': collect(people[-1]['name'](_))}]


@pytest.mark.parametrize("length", [2, 3])
def test_two_and_three_hops(length, session):
    graph = make_social()
    assert same(hops(graph, length), graph, session)


def test_friends_of_friends(session):
    graph = make_social()
    User = graph.label("User")
    query = (user := User())['FRIENDS_WITH'](friend := User())['FRIENDS_WITH'](foaf := User())[
        user['name'] == 'Alice', foaf != user, foaf != friend,
        {'user': user['name'], 'friends': collect(friend['name'](_)), 'foaf': collect(foaf['name'](_))}]
    [row] = same(query, graph, session)
    assert sorted(row['foaf']) == ['Bob', 'Carol', 'Dave', 'Erin']


def test_recommendations_with_not_exists(session):
    graph = make_movies()
    Person, Movie = graph.label("Person"), graph.label("Movie")
    keanu = Person[{'name': 'Keanu Reeves'}]
    co, coco = Person(), Person()
    query = (keanu['ACTED_IN':](Movie)[:'ACTED_IN'](co) & co['ACTED_IN':](Movie)[:'ACTED_IN'](coco)
             & ~keanu['ACTED_IN':]()[:'ACTED_IN'](coco) & (keanu != coco))[
        {'who': coco['name'], 'strength': count(coco)}, -count(coco), +coco['name']][:7]
    assert len(same(query, graph, session)) == 2


@pytest.mark.parametrize("companies", ['Drachenblut Delikatessen', 'Nothing Bought Ltd',
                                       ['Alfreds Futterkiste', 'Nothing Bought Ltd']])
def test_optional_match_with_edge_properties(companies, session):
    graph = make_shop()
    same(totals_query(graph, companies), graph, session)


def test_chained_optionals_and_conditions_inside_and_outside(session):
    graph = make_social()
    graph.add_node("gina", "User", {"name": "Gina"})
    User = graph.label("User")
    u, f, ff = User(), User(), User()
    same(u[+u['FRIENDS_WITH':](f)[f['age'] > 30], +f['FRIENDS_WITH':](ff), u['name'], f, ff], graph, session)
    with_filter = u[+u['FRIENDS_WITH':](f), f['age'] > 30, u['name'], f['name']]
    session.run("MATCH (n) DETACH DELETE n").consume()
    assert all(friend for _name, friend in same(with_filter, graph, session))


def test_agex_membership_arithmetic_and_aggregates(session):
    graph = make_social()
    User = graph.label("User")
    a, b = User(), User()
    query = a['FRIENDS_WITH':](b)[
        matches(Agex([o, o]), a['age'], b['name']),
        a['name'] == {'Alice', 'Bob', 'Carol', 'Erin'},
        {'who': a['name'], 'n': count(), 'sum': total(b['age']), 'mean': avg(b['age']), 'low': least(b['age']),
         'high': greatest(b['name']), 'all': collect(b), 'half': total(b['age'] / 2)},
        -total(b['age']), +a['name']]
    same(query, graph, session)


def test_nodes_edges_matches_distinct_and_slices(session):
    graph = make_social()
    graph.add_edge("alice", "FRIENDS_WITH", "bob", {"since": 2001})
    graph.add_edge("dave", "FRIENDS_WITH", "dave")
    User = graph.label("User")
    a, b, c, r = User(), User(), User(), Rel("FRIENDS_WITH")
    for query in [
        a[r](b),
        a[r:](b)[r, a, -b['age']][2:6],
        a[r:](b)[{'edges': collect(r), 'n': count(r)}],
        a['FRIENDS_WITH'](b)['FRIENDS_WITH'](c)[c['name'](_), +c['name']][1:3],
        a['FRIENDS_WITH'](b)[a, count(b(_)), -a],
        a[+a[r:](b), a['name'], r, -r],
    ]:
        session.run("MATCH (n) DETACH DELETE n").consume()
        same(query, graph, session)


def test_aggregates_over_nothing(session):
    graph = make_social()
    u = graph.label("User")()
    nobody = u[u['name'] == 'Nobody', {'n': count(u), 'all': count(), 'total': total(u['age']),
                                       'mean': avg(u['age']), 'low': least(u['age']), 'list': collect(u)}]
    same(nobody, graph, session)
    session.run("MATCH (n) DETACH DELETE n").consume()
    assert same(u[u['name'] == 'Nobody', {'name': u['name'], 'n': count(u)}], graph, session) == []


# Each of these is a place where Neo4j's own behaviour differs from FIRE's.
def odd_values() -> Graph:
    g = Graph()
    for i, value in enumerate([7, 2.5, True, False, "7", "a", date(2026, 1, 2), datetime(2025, 1, 2, 3, 4), 0, None]):
        g.add_node(f"n{i}", "N", {"v": value, "k": i})
    return g


@pytest.mark.parametrize("build", [
    pytest.param(lambda n: n[n['k'], n['v'] / 2], id="integer division is true division"),
    pytest.param(lambda n: n[n['k'], n['k'] / n['v']], id="division by zero is null"),
    pytest.param(lambda n: n[n['k'], n['v'] + 1, n['v'] * 2], id="arithmetic on non-numbers is null"),
    pytest.param(lambda n: n[n['v'] + "x" == "ax", n['k']], id="strings do not concatenate"),
    pytest.param(lambda n: n[~(n['v'] == set()), n['k']], id="null is not in an empty list"),
    pytest.param(lambda n: n[n['k'], n['v'], +n['v']], id="mixed kinds sort FIRE's way, ascending"),
    pytest.param(lambda n: n[n['k'], n['v'], -n['v']], id="mixed kinds sort FIRE's way, descending"),
    pytest.param(lambda n: n[n['v'](_), +n['v']], id="distinct keeps 1 and true apart"),
    pytest.param(lambda n: n[n['v'] < 8, n['k']], id="ordering across kinds is unknown"),
])
def test_neo4j_differences_are_translated_away(build, session):
    graph = odd_values()
    same(build(graph.label("N")()), graph, session)


@pytest.mark.parametrize("build", [
    pytest.param(lambda a, b, r: a[r:](b)[a['name'], +collect(r)], id="edges"),
    pytest.param(lambda a, b, r: a[r:](b)[a['name'], -collect(b)], id="nodes"),
    pytest.param(lambda a, b, r: a[r:](b)[a['name'], +collect(b['v'])], id="mixed values"),
    pytest.param(lambda a, b, r: a[r:](b)[{'n': a['name'], 'all': collect(b['v'])}, -collect(b['v'])], id="selected"),
])
def test_ordering_by_a_collected_list(build, session):
    """Regression, found by the differential test: Neo4j ordered list contents its own way."""
    graph = Graph()
    for i, value in enumerate([3, "a", True, 1.5, date(2026, 1, 1), 2]):
        graph.add_node(f"n{i}", "N", {"name": f"n{i}", "v": value})
    for source, target in [(0, 1), (0, 5), (1, 2), (2, 3), (3, 4), (4, 0), (5, 3)]:
        graph.add_edge(f"n{source}", "R", f"n{target}")
    N = graph.label("N")
    same(build(N(), N(), Rel("R")), graph, session)


@pytest.mark.parametrize("name", ["a`b", "x> ?y", "} DETACH DELETE n //", "é ☃", "with space"])
def test_hostile_names_and_values_round_trip(name, session):
    graph = make_social()
    graph.add_node("odd", name, {name: name})
    graph.add_edge("odd", name, "alice")
    u = graph.label(name)()
    assert len(same(u[name:]()[u[name] == name, u], graph, session)) == 1
    assert session.run("MATCH (n) RETURN count(n) AS n").single()["n"] == 7


def test_graphs_move_in_and_out(session):
    graph = make_shop()
    graph.add_node("lonely", properties={"when": date(2026, 1, 2), "at": datetime(2026, 1, 2, 3, 4, 5)})
    load(graph, session)
    assert read_graph(session) == graph
    with pytest.raises(ValueError, match="already has"):
        load(graph, session)


def test_a_second_graph_cannot_reuse_edge_ids(session):
    """Regression: only node ids were checked, so two edges could share an id."""
    first, second = Graph(), Graph()
    for graph, names in [(first, "ab"), (second, "cd")]:
        for name in names:
            graph.add_node(name)
        graph.add_edge(names[0], "R", names[1])  # both are called e1
    load(first, session)
    with pytest.raises(ValueError, match="already has an edge"):
        load(second, session)
    assert read_graph(session) == first


def test_loading_a_refused_value_writes_nothing(session):
    graph = make_social()
    graph.add_node("bad", properties={"x": Decimal("1")})
    with pytest.raises(Untranslatable):
        load(graph, session)
    assert session.run("MATCH (n) RETURN count(n) AS n").single()["n"] == 0


def test_a_database_volve_did_not_write(session):
    """Ids fall back to element ids, and list properties come back as lists."""
    session.run("CREATE (:City {name: 'A', tags: ['x', 'y']})-[:ROAD {km: 3}]->(:City {name: 'B'})").consume()
    try:
        City = Label("City")
        a, b, road = City[{'name': 'A'}], City(), Rel("ROAD")
        [row] = run_cypher(a[road:](b)[a, road, b['name']], session)
        node, edge, name = row
        assert node["tags"] == ["x", "y"] and edge["km"] == 3 and name == "B" and edge.source == node.id
    finally:
        session.run("MATCH (n) DETACH DELETE n").consume()  # or the guard would refuse the next run


def unordered(value):
    """Rows and collected lists with their order removed."""
    if isinstance(value, list):
        return sorted((unordered(item) for item in value), key=repr)
    if isinstance(value, tuple):
        return tuple(unordered(item) for item in value)
    if isinstance(value, dict):
        return {key: unordered(item) for key, item in value.items()}
    return value


@pytest.mark.parametrize("exact", [True, False])
@pytest.mark.parametrize("seed", range(150))
def test_random_patterns_agree(seed, exact, session):
    graph, pattern = random_case(20_000 + seed, target="cypher")
    if not exact:  # the database chooses the order, so also which rows a limit keeps
        pattern = replace(pattern, skip=0, limit=None)
    load(graph, session)
    expected, got = pattern.run(graph), run_cypher(pattern, session, exact)
    if not exact:
        expected, got = unordered(expected), unordered(got)
    assert close(expected, got), f"memory {expected}\nneo4j  {got}\n{to_cypher(pattern, exact)}"
