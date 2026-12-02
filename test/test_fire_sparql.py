"""Volve pattern -> SPARQL -> the same results as the in-memory executor."""

import operator
from decimal import Decimal
from functools import reduce

import pytest
import rdflib

from conftest import make_movies, make_shop, make_social
from random_queries import random_case
from test_fire_ideas import totals_query
from volve import Agex, Nom, Pod, o
from volve.fire import Label, Rel, collect, count, matches, total
from volve.fire.rdf import Vocabulary, dumps, from_rdf, to_rdf
from volve.fire.sparql import Untranslatable, run_sparql, to_sparql

_ = Nom()


def same(pattern, graph):
    """Run on both backends, via a Turtle round trip, and require identical rows."""
    expected = pattern.run(graph)
    rdf = rdflib.Graph().parse(data=dumps(graph), format="turtle")
    assert run_sparql(pattern, rdf) == expected
    return expected


def friends(graph, hops: int):
    User = graph.label("User")
    me = User[{'name': 'Alice'}]
    people = [me]
    pattern = None
    for _hop in range(hops):
        people.append(User())
        step = people[-2]['FRIENDS_WITH'](people[-1])
        pattern = step if pattern is None else pattern & step
    last = people[-1]
    return pattern[last != me, {'from': me['name'], 'to': collect(last['name'](_))}]


@pytest.mark.parametrize("format", ["turtle", "json-ld"])
@pytest.mark.parametrize("hops", [2, 3])
def test_two_and_three_hops_round_trip(hops, format):
    graph = make_social()
    query = friends(graph, hops)
    rdf = rdflib.Graph().parse(data=dumps(graph, format), format=format)
    rows = query.run()
    assert rows and run_sparql(query, rdf) == rows


def test_friends_of_friends():
    graph = make_social()
    User = graph.label("User")
    query = (user := User())['FRIENDS_WITH'](friend := User())['FRIENDS_WITH'](foaf := User())[
        user['name'] == 'Alice', foaf != user, foaf != friend,
        {'user': user['name'], 'friends': collect(friend['name'](_)), 'foaf': collect(foaf['name'](_))}]
    [row] = same(query, graph)
    assert sorted(row['foaf']) == ['Bob', 'Carol', 'Dave', 'Erin']


def test_logex_trees_become_filters():
    graph = make_social()
    u = graph.label("User")()
    query = u[u['age'] == ((_ > 20) & (_ < 35)) | (_ >= 50), u['name']]
    assert same(query, graph) == [("Alice",), ("Bob",), ("Erin",)]
    text = to_sparql(query).text
    assert "FILTER(" in text and "||" in text and " > " in text and " < " in text


def test_unknown_and_false_is_false():
    """Regression, found by the differential test: rdflib's && errors here."""
    graph = make_social()
    u = graph.label("User")()
    query = u[~((u['age'] > 1) & (u['name'] == 'nobody')), u['name'] == 'Frank', u['name']]
    assert same(query, graph) == [("Frank",)]


@pytest.mark.parametrize("negate", [False, True])
def test_a_missing_value_is_unknown_not_unequal(negate):
    """Regression: rdflib's isNumeric returns false, not an error, for an unbound variable."""
    graph = make_social()
    u = graph.label("User")()
    condition = u['age'] != 34
    rows = same(u[~condition if negate else condition, u['name']], graph)
    assert ("Frank",) not in rows and rows


def test_agex_rows_become_filters():
    graph = make_social()
    User = graph.label("User")
    a, b = User(), User()
    query = a['FRIENDS_WITH':](b)[matches(Agex(['Alice', o, _ > 30]), a['name'], b['name'], b['age']), b['name']]
    assert same(query, graph) == [("Carol",)]
    assert "BOUND(" in to_sparql(query).text


def test_negation_and_missing_values():
    graph = make_social()
    u = graph.label("User")()
    assert same(u[~(u['age'] > 30), u['name']], graph) == [("Bob",), ("Dave",)]
    assert same(u[(u['age'] > 30) | (u['name'] == 'Frank'), u['name']], graph)[-1] == ("Frank",)
    assert same(u[u['age'] == None, u['name']], graph) == [("Frank",)]  # noqa: E711


def test_not_exists():
    graph = make_movies()
    Person, Movie = graph.label("Person"), graph.label("Movie")
    keanu = Person[{'name': 'Keanu Reeves'}]
    co, coco = Person(), Person()
    query = (keanu['ACTED_IN':](Movie)[:'ACTED_IN'](co) & co['ACTED_IN':](Movie)[:'ACTED_IN'](coco)
             & ~keanu['ACTED_IN':]()[:'ACTED_IN'](coco) & (keanu != coco))[
        {'who': coco['name'], 'strength': count(coco)}, -count(coco), +coco['name']]
    assert same(query, graph) == [{'who': 'Natalie Portman', 'strength': 1}, {'who': 'Tom Hanks', 'strength': 1}]
    assert "EXISTS" in to_sparql(query).text


@pytest.mark.parametrize("companies", ['Drachenblut Delikatessen', 'Nothing Bought Ltd',
                                       ['Alfreds Futterkiste', 'Nothing Bought Ltd']])
def test_optional_match_with_edge_properties(companies):
    graph = make_shop()
    same(totals_query(graph, companies), graph)


def test_a_chained_optional_does_not_rebind_a_missing_variable():
    graph = make_social()
    graph.add_node("gina", "User", {"name": "Gina"})
    User = graph.label("User")
    u, f, ff = User[{'name': 'Gina'}], User(), User()
    query = u[+u['FRIENDS_WITH':](f), +f['FRIENDS_WITH':](ff), u['name'], f, ff]
    assert same(query, graph) == [("Gina", None, None)]
    # Without the marker, SPARQL would bind `f` freely in the second OPTIONAL.
    assert "BOUND(?m0)" in to_sparql(query).text


def test_where_inside_and_after_an_optional_part():
    graph = make_social()
    User = graph.label("User")
    u, f = User(), User()
    inside = u[+u['FRIENDS_WITH':](f)[f['age'] > 30], u['name'], f['name'], +u['name']]
    after = u[+u['FRIENDS_WITH':](f), f['age'] > 30, u['name'], f['name'], +u['name']]
    kept = same(inside, graph)
    assert ("Frank", None) in kept and ("Dave", None) in kept
    filtered = same(after, graph)
    assert all(friend is not None for _name, friend in filtered) and len(filtered) < len(kept)


def test_edge_variables_and_parallel_edges():
    graph = make_social()
    graph.add_edge("alice", "FRIENDS_WITH", "bob", {"since": 2001})
    graph.add_edge("dave", "FRIENDS_WITH", "dave")
    User = graph.label("User")
    a, b, r = User(), User(), Rel("FRIENDS_WITH")
    same(a[r](b)[a['name'], r, b['name']], graph)
    same(a[r:](b)[r['since'] == None, count()], graph)  # noqa: E711


def test_results_without_a_selection():
    graph = make_social()
    User = graph.label("User")
    a, b = User(), User()
    rows = same(a['FRIENDS_WITH':](b)['FRIENDS_WITH':](User), graph)
    assert rows and rows[0][a].labels == {"User"}


def test_aggregates_order_and_limits():
    graph = make_shop()
    Order, Product = graph.label("Order"), graph.label("Product")
    o_, p, line = Order(), Product(), Rel("ORDERS")
    query = o_[line:](p)[{'product': p['productName'], 'sold': total(line['quantity'])},
                         -total(line['quantity'])][:2]
    assert same(query, graph) == [{'product': 'Chocolade', 'sold': 16}, {'product': 'Queso', 'sold': 3}]


@pytest.mark.parametrize("name", ['O\'Brien', 'x" || true) #', 'line\nbreak', '\\', '"""', '} UNION { ?s ?p ?o', '☃'])
def test_strings_cannot_escape_their_literal(name):
    graph = make_social()
    graph.add_node("odd", "User", {"name": name})
    u = graph.label("User")()
    assert same(u[u['name'] == name, u], graph) == [(graph.node("odd"),)]


@pytest.mark.parametrize("label", ["x> ?y <z", "a b", "} #", "%20", "é"])
def test_names_cannot_escape_their_iri(label):
    graph = make_social()
    graph.add_node("odd", label, {label: 1})
    graph.add_edge("odd", label, "alice")
    u = graph.label(label)()
    assert len(same(u[label:]()[u[label] == 1, u], graph)) == 1


@pytest.mark.parametrize("negate", [False, True])
def test_an_undirected_hop_inside_exists(negate):
    """Regression, found by the differential test: rdflib dropped incoming matches here."""
    graph = make_social()
    User = graph.label("User")
    u = User()
    linked = u['FRIENDS_WITH'](User[{'name': 'Alice'}]).exists()
    rows = same(u[~linked if negate else linked, u['name']], graph)
    # Bob and Carol are only reachable from Alice against the edge direction.
    assert (rows == [("Bob",), ("Carol",)]) is not negate


def test_decimals_and_floats_compare_exactly_on_both_backends():
    """Regression, found by the differential test."""
    graph = make_social()
    graph.add_node("odd", "User", {"name": "Odd", "age": Decimal("0.1")})
    u = graph.label("User")()
    assert same(u[u['age'] == 0.1, u['name']], graph) == []
    assert same(u[u['age'] == Decimal("0.1"), u['name']], graph) == [("Odd",)]


def test_an_equality_filter_starts_the_query():
    """Otherwise rdflib enumerates every path in the graph and filters afterwards."""
    graph = make_social()
    query = friends(graph, 2)
    text = to_sparql(query).text
    assert text.index('= "Alice"') < text.index("rdf-syntax-ns#subject")


def test_long_condition_chains_do_not_overflow_rdflibs_parser():
    graph = make_social()
    u = graph.label("User")()
    any_of = reduce(operator.or_, [u['age'] == age for age in range(60)])
    all_of = reduce(operator.and_, [u['age'] != age for age in range(100, 160)])
    assert same(u[any_of, all_of, u['name'], +u['name']], graph) == [
        ("Alice",), ("Bob",), ("Carol",), ("Dave",), ("Erin",)]


# --- plain triples ------------------------------------------------------------------------


def test_plain_mode_queries_rdf_that_volve_did_not_write():
    turtle = """
    @prefix v: <urn:volve:vocab:> . @prefix ex: <urn:ex:> .
    ex:a a v:User ; v:name "A" ; v:knows ex:b .
    ex:b a v:User ; v:name "B" ; v:knows ex:c, ex:a .
    ex:c a v:User ; v:name "C" .
    """
    User = Label("User")
    x, y, z = User(), User(), User()
    query = x['knows':](y)['knows':](z)[x != z, x['name'], z['name']]
    rdf = rdflib.Graph().parse(data=turtle)
    assert run_sparql(query, rdf, edges="plain") == [("A", "C")]
    assert run_sparql(query, rdf, edges="reified") == []  # there are no rdf:Statements
    # a <-> b are two triples, so an undirected hop sees two edges.
    pair = x['knows'](y)[x['name'] == 'A', y['name']]
    assert run_sparql(pair, rdf, edges="plain") == [("B",), ("B",)]


@pytest.mark.parametrize("build", [
    lambda x, y, r: x[r:](y)[r],
    lambda x, y, r: x[r:](y)[r['k']],
    lambda x, y, r: x[r:](y)[r['k'] == 1],
    lambda x, y, r: x[r:](y)[r != None],  # noqa: E711
    lambda x, y, r: x[r:](y)[r['k'] + 1 > 0],
    lambda x, y, r: x[r:](y)[x['v'] == r['k']],
    lambda x, y, r: x[~x[r:](y)[r == None]],  # noqa: E711
])
def test_plain_mode_cannot_see_edges(build):
    from volve.fire import NodeVar
    with pytest.raises(Untranslatable):
        to_sparql(build(NodeVar(), NodeVar(), Rel("R")), edges="plain")


def test_arbitrary_python_pods_are_untranslatable_not_ignored():
    graph = make_social()
    u = graph.label("User")()
    query = u[u['age'] == Pod(lambda v: v % 2 == 0, "even"), u]
    assert query.run()
    with pytest.raises(Untranslatable, match="only runs in memory"):
        run_sparql(query, to_rdf(graph))


def test_a_vocabulary_points_volve_names_at_an_existing_ontology():
    turtle = """
    @prefix foaf: <http://xmlns.com/foaf/0.1/> . @prefix ex: <http://example.org/> .
    ex:alice a foaf:Person ; foaf:name "Alice" ; foaf:knows ex:bob .
    ex:bob a foaf:Person ; foaf:name "Bob" ; foaf:knows ex:carol .
    ex:carol a foaf:Person ; foaf:name "Carol" .
    """
    foaf = "http://xmlns.com/foaf/0.1/"
    vocabulary = Vocabulary(labels={"Person": foaf + "Person"}, relations={"knows": foaf + "knows"},
                            properties={"name": foaf + "name"})
    Person = Label("Person")
    me, friend, theirs = Person[{'name': 'Alice'}], Person(), Person()
    query = me['knows':](friend)['knows':](theirs)[friend['name'], theirs['name']]
    rdf = rdflib.Graph().parse(data=turtle)
    assert run_sparql(query, rdf, vocabulary, edges="plain") == [("Bob", "Carol")]
    assert query.run(from_rdf(rdf, vocabulary)) == [("Bob", "Carol")]


def test_unknown_edge_mode():
    from volve.fire import NodeVar
    x = NodeVar()
    with pytest.raises(ValueError):
        to_sparql(x['R']()[x], edges="star")


# --- differential -------------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(150))
def test_random_patterns_agree(seed):
    graph, pattern = random_case(seed)
    expected = pattern.run(graph)
    assert run_sparql(pattern, to_rdf(graph)) == expected, to_sparql(pattern).text


@pytest.mark.parametrize("seed", range(60))
def test_random_patterns_agree_on_plain_triples(seed):
    graph, pattern = random_case(10_000 + seed, plain=True)
    nodes = [v for v in pattern.all_variables() if not isinstance(v, Rel)]
    query = pattern[tuple(nodes)]
    expected = query.run(graph)
    assert run_sparql(query, to_rdf(graph), edges="plain") == expected, to_sparql(query, edges="plain").text
