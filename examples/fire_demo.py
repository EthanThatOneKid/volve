"""FIRE end to end: 2-hop and 3-hop queries in memory, then the same queries over SPARQL.

Run from the repository root::

    pip install -e .          # or: pip install rdflib
    PYTHONPATH=src python examples/fire_demo.py

Exits with an error if the two backends ever disagree.
"""

import rdflib

from volve import Nom
from volve.fire import Graph, collect
from volve.fire.rdf import dumps
from volve.fire.sparql import run_sparql, to_sparql

_ = Nom()


def social_graph() -> Graph:
    g = Graph()
    for name, age in [("alice", 34), ("bob", 27), ("carol", 41), ("dave", 19), ("erin", 52), ("frank", 30)]:
        g.add_node(name, "User", {"name": name.title(), "age": age})
    for a, b in [("alice", "bob"), ("alice", "carol"), ("bob", "carol"), ("bob", "dave"),
                 ("carol", "dave"), ("carol", "erin"), ("erin", "frank")]:
        g.add_edge(a, "FRIENDS_WITH", b)
    return g


def two_hops(User):
    """Friends of friends, from the sketch in docs/ideas.py."""
    return (user := User())['FRIENDS_WITH'](friend := User())['FRIENDS_WITH'](friendOfAFriend := User())[
        user['name'] == 'Alice',
        friendOfAFriend != user,
        friendOfAFriend != friend,
        {
            'user': user['name'],
            'friends': collect(friend['name'](_)),
            'friendsOfAFriend': collect(friendOfAFriend['name'](_)),
        },
    ]


def three_hops(User):
    """Adults reachable in exactly three hops without revisiting anyone."""
    me = User[{'name': 'Alice'}]
    a, b, c = User(), User(), User()
    return (me['FRIENDS_WITH'](a)['FRIENDS_WITH'](b)['FRIENDS_WITH'](c)).simple()[
        c['age'] == (_ >= 30),
        {'name': c['name'](_), 'age': c['age']},
        +c['name'],
    ]


def main() -> None:
    graph = social_graph()
    turtle = dumps(graph, "turtle")
    rdf = rdflib.Graph().parse(data=turtle, format="turtle")
    print(f"{graph!r} -> {len(rdf)} RDF triples\n")

    for title, build in [("2 hops", two_hops), ("3 hops", three_hops)]:
        query = build(graph.label("User"))
        in_memory = query.run()
        over_sparql = run_sparql(query, rdf)
        print(f"== {title}: {query!r}")
        print("in memory:", in_memory)
        print("SPARQL:   ", over_sparql)
        if in_memory != over_sparql:
            raise SystemExit(f"{title}: the backends disagree\n{to_sparql(query)}")
        print("identical\n")

    print("== The SPARQL for the 3-hop query")
    print(to_sparql(three_hops(graph.label("User"))))


if __name__ == "__main__":
    main()
