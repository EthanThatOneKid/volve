# FIRE: graph queries in Volve

FIRE is the graph element of [specs.py](specs.py). It has an in-memory labelled property
graph, a pattern language taken from the Cypher sketches in [ideas.py](ideas.py), a
translation to Cypher for Neo4j, and a bridge to RDF and SPARQL.

```python
from volve import Nom
from volve.fire import Graph, collect

_ = Nom()
g = Graph()
g.add_node("alice", "User", {"name": "Alice"})
g.add_node("bob", "User", {"name": "Bob"})
g.add_node("carol", "User", {"name": "Carol"})
g.add_edge("alice", "FRIENDS_WITH", "bob")
g.add_edge("bob", "FRIENDS_WITH", "carol")
User = g.label("User")

query = (user := User())['FRIENDS_WITH'](friend := User())['FRIENDS_WITH'](foaf := User())[
    user['name'] == 'Alice',
    foaf != user,
    {'friends': collect(friend['name'](_)), 'foaf': collect(foaf['name'](_))},
]
query()   # [{'friends': ['Bob'], 'foaf': ['Carol']}]

from volve.fire.rdf import to_rdf
from volve.fire.sparql import run_sparql, to_sparql
run_sparql(query, to_rdf(g))   # the same rows
print(to_sparql(query))        # the SPARQL that ran

from volve.fire.cypher import to_cypher
print(to_cypher(query, exact=False))   # Cypher; run_cypher(query, session) executes it
```

A longer demo is [examples/fire_demo.py](../examples/fire_demo.py).

| Module | Contents | Needs |
| --- | --- | --- |
| `volve.fire` | graph, patterns, in-memory executor | nothing |
| `volve.fire.cypher` | translation to Cypher; running and loading on Neo4j | nothing to translate; the Neo4j driver (`volve[neo4j]`) to connect |
| `volve.fire.rdf` | RDF import and export, Turtle, JSON-LD | rdflib |
| `volve.fire.sparql` | translation to SPARQL, execution | rdflib |
| `volve.fire.experimental.provenance` | named graphs per source | rdflib |
| `volve.fire.experimental.shacl` | SHACL validation | pySHACL (`volve[shacl]`) |

## Graph model

A directed **multigraph** with properties.

* **Node:** a string id, a set of labels, properties, and optionally an explicit IRI.
* **Edge:** a string id, one type, a source, a target, properties. Parallel edges and
  self-loops are allowed.
* **Property values** are single scalars: `bool`, `int`, `float`, `Decimal`, `str`,
  `date`, naive `datetime`. `None` means absent. Lists, maps, NaN, infinity and
  timezone-aware datetimes are refused, so that every graph has a faithful RDF form.
* **Indexes:** by label, by edge type, and adjacency by `(node, type)` in both directions.
* Nodes and edges are immutable. There is no update or delete yet.

## Writing patterns

| Volve | Cypher |
| --- | --- |
| `u := User()` | `(u:User)`, a new variable |
| `User` as a hop target | `(:User)`, anonymous |
| `x['R':]()` | `(x)-[:R]->()` |
| `User[{'name': 'Al'}]` | `(:User {name: 'Al'})` |
| `x['R':](y)` | `(x)-[:R]->(y)` |
| `x[:'R'](y)` | `(x)<-[:R]-(y)` |
| `x['R'](y)` | `(x)-[:R]-(y)` |
| `r := Rel('R')`, then `x[r:](y)`, `r['k']` | `(x)-[r:R]->(y)`, `r.k` |
| `p & q` | comma-separated paths in one `MATCH` |
| `p[condition]` | `WHERE` |
| `~p`, `p.exists()` | `NOT (...)`, `EXISTS { ... }` |
| `p[+q]`, `p.optional(q)` | `OPTIONAL MATCH` |
| `p[{'n': x['name']}]` | `RETURN x.name AS n` |
| `x['name'](_)`, `p.distinct()` | `DISTINCT` |
| `count(x)`, `collect(x)`, `sum_`, `min_`, `max_`, `avg` | the aggregates |
| `+x['k']`, `-count(x)` | `ORDER BY ... ASC / DESC` |
| `p[:5]`, `p[5:10]` | `LIMIT`, `SKIP` |
| `p.simple()` | no Cypher equivalent: no node is visited twice |

A pattern is immutable and lazy. Run it with `p()`, `list(p)` or `p.run(graph)`.

## Binding semantics

* **A variable is a Python object.** Every use of the same object is the same variable:
  it binds one node (or edge) and keeps that binding across hops. This is what closes a
  cycle: `x['R':](y)['R':](z)['R':](x)` finds triangles.
* **Search** is depth-first with backtracking. It extends from bound variables where it
  can, starts from the smallest label index otherwise, and applies each condition as soon
  as its variables are bound.
* **Edge uniqueness** (Cypher's rule): within one scope, an edge is used at most once, so
  a path cannot walk straight back. Nodes may be revisited through other edges.
  `simple()` additionally makes distinct node variables bind distinct nodes.
* **Scopes** are the required pattern, each optional part, and each exists sub-pattern.
  Uniqueness does not cross scopes, as it does not cross `MATCH` clauses in Cypher.
* Without variable-length paths every query is finite, so cycles cannot cause loops.
* Variables that appear only inside `~p` are existential.

### Results

* With no selection, each result is a `Match`: `match[variable]` is a `Node`, `Edge` or
  `None`.
* A dict selection gives dict rows. Positional selection gives tuple rows. They cannot be
  mixed.
* As in Cypher, if any column is an aggregate, rows are grouped by the other columns.
* With `DISTINCT` or aggregation, you can order only by selected expressions (or by an
  aggregate).
* **Order is deterministic.** Matches are first sorted by element id, in order of the
  variables, and `ORDER BY` is a stable sort after that. Nulls sort last ascending and
  first descending.

## Conditions and unknown values

Conditions are `Logex` subclasses, so `&`, `|` and `~` combine them. Truth is
**three-valued** (true, false, unknown), as in Cypher and SPARQL:

* Reading a missing property gives null, and comparing null gives unknown.
* `~unknown` is unknown. `unknown | true` is true. `unknown & false` is false.
* A match is kept only if every condition is true.
* `x == None` and `x != None` test presence; `x == o` also means "present".
* Values of different kinds are never equal and cannot be ordered: `True`, `1` and `'1'`
  are three different values. Numbers compare exactly, so `Decimal('0.1') != 0.1`.
* `x['a'] == (_ > 5) & (_ < 9)` applies a Pod tree. `x['a'] == {'p', 'q'}` is membership.
  In a dict filter, a list also means "one of".
* `matches(Agex([o, 'Bob', _ > 3]), a['name'], b['name'], c['age'])` applies an Agex to a
  fixed-width row. `...` is not supported there.
* A custom `Pod(lambda ...)` works in memory only; it cannot be translated.

Python would silently misread some expressions, so they raise instead: `and`, `or`,
`not`, chained comparisons (`1 < x['a'] < 5`), `{*x['name']}`, `len(x)`, and comparing
bare labels.

## OPTIONAL

`query[+part]` is a left outer join, matching Cypher's `OPTIONAL MATCH`:

1. The required pattern and its conditions are matched.
2. Each optional part is tried for each match, in the order written. All its matches are
   kept. If it has none, the match is kept once with the part's new variables null.
3. A condition **inside** the part (`+x['R':](y)[y['k'] > 1]`) decides which optional
   matches count. A condition on the **outer** query that mentions an optional variable
   filters the joined rows, which can remove the nulls.
4. A part that continues from a variable an earlier part left null matches nothing.

Not supported: an optional part nested inside another, a projection inside a part, and
`~p` or `exists` that refers to a variable from an optional part. In any query, an edge
variable can appear in only one hop.

One difference from Cypher: the sketch's query that *begins* with `OPTIONAL MATCH`
returns a row of nulls when nothing matches. FIRE needs at least one required node, so
that case returns no rows.

Tests: [test_fire_optional.py](../test/test_fire_optional.py).

## Cypher and Neo4j

The in-memory graph is a labelled property graph with Cypher-like semantics.
`volve.fire.cypher` runs the same patterns in a real database.

```python
import neo4j
from volve.fire.cypher import load, read_graph, run_cypher, to_cypher

with neo4j.GraphDatabase.driver(uri, auth=auth) as driver, driver.session() as session:
    load(g, session)                  # one transaction; refuses node or edge ids already present
    rows = run_cypher(query, session) # the same rows as query()
    copy = read_graph(session)        # the whole database as a Volve graph
```

**The whole query runs in the database:** `MATCH`, `WHERE`, `OPTIONAL MATCH`,
`EXISTS { }`, aggregation, `DISTINCT`, `ORDER BY`, `SKIP` and `LIMIT`. This differs from
the SPARQL path, so here the comparison tests cover grouping and ordering too.

| Pattern | Cypher |
| --- | --- |
| hops, `p & q` | comma-separated paths in one `MATCH` |
| conditions | `WHERE`; every value is a parameter |
| `+q` | `OPTIONAL MATCH ... WHERE` |
| condition on an optional variable | `WITH * WHERE`, so it filters the joined rows |
| `~q`, `q.exists()` | `NOT (EXISTS { MATCH ... })` |
| `simple()` | `n0 <> n1` for each pair |

**Exact and plain.** By default (`exact=True`) rows come back exactly as in memory, which
needs extra sorting. `exact=False` writes plainer Cypher and lets the database choose the
order of unordered results, including which rows a `LIMIT` keeps. With the default, a
query that returns, groups or collects many rows sorts every match in the database; use
`exact=False` for large results.

**Existing databases** work: nodes and edges without a Volve id use the database's element
id, and list properties are returned as lists. `read_graph` refuses list properties.

### Where Neo4j differs from FIRE

Checked against Neo4j 2026.10.2. With `run_cypher` the translation makes the database
behave like FIRE. If you write Cypher by hand, expect the middle column.

| Expression | Neo4j | FIRE |
| --- | --- | --- |
| `7 / 2` | `3` | `3.5` |
| `1 / 0` | error (floats give infinity) | null |
| `'a' + 1` | `'a1'` | null |
| `null IN []` | `false` | unknown |
| `ORDER BY` over mixed kinds | dates, strings, booleans, numbers | booleans, numbers, strings, dates |

Two differences remain:

* `min` and `max` over values of different kinds return a value in Neo4j and raise in
  memory.
* Integers are 64-bit in Neo4j and unlimited in memory; overflow is an error there.

Not translatable: `Decimal` values (Neo4j has no decimal type), integers beyond 64 bits,
timezone-aware datetimes, arbitrary Python Pods, `min`/`max`/`sum` of a node or edge, and
names containing a backslash (Neo4j expands `\uXXXX` even inside quoted names, which
would let a name inject Cypher).

Tested with Neo4j 2026.10.2 and 5.26.34, and drivers 6.4.1 and 5.28.0. Other Cypher
databases have not been tried.

### GQL

GQL is the ISO standard graph query language (ISO/IEC 39075:2024). **Volve does not
support it.** The matching core (`MATCH`, `OPTIONAL MATCH`, `WHERE`, `EXISTS { }`,
`RETURN`, `ORDER BY`) is shared, but the Cypher written here also uses `WITH`,
`x IN $list`, `toFloat`, `elementId`, `startNode`, `endNode`, `type` and `collect`, which
the [open GQL grammar](https://github.com/opengql/grammar) does not provide in that form.
A GQL dialect would also need to ask for `DIFFERENT EDGES` explicitly, because vendors
disagree on the default, and to turn an empty `sum` into 0, since GQL gives null.

### Performance

Random graphs on Neo4j 2026.10.2 in Docker, warm plan cache, 3 hops, counting matches.

| Graph (nodes / edges) | Query | In memory | Neo4j |
| --- | --- | --- | --- |
| 1000 / 3000 | undirected, from one named node | 4 ms | 3 ms |
| 20000 / 60000 | undirected, from one named node | 85 ms | 13 ms |
| 20000 / 60000 | directed, no filter (539081 matches) | 11 s | 0.23 s |

## RDF mapping

### Edge properties: the property-graph and RDF mismatch

A Cypher edge has identity and properties. An RDF triple has neither.

| Option | For | Against |
| --- | --- | --- |
| **`rdf:Statement` reification plus the plain triple (chosen)** | standard RDF 1.1; works in rdflib, Turtle and JSON-LD; keeps parallel edges; plain consumers still see `a p b` | about five triples per edge, plus one per property; verbose, slower queries |
| RDF-star / RDF 1.2 triple terms | compact, designed for this | rdflib 7.6.0 cannot parse it |
| Edge as its own node (`edge source a; target b`) | simple queries | no direct `a p b` triple, so other RDF tools do not see the relationship |
| One named graph per edge | direct triples | uses up named graphs, which provenance needs |

**Tradeoff accepted:** more triples and slower SPARQL in return for exact, standard,
two-way mapping. If rdflib gains RDF 1.2 support, `rdf.py` and the `reified` branch of
`sparql.py` are the places to change.

For `a -KNOWS {since: 2020}-> b` with edge id `k1`:

```turtle
n:a a volve:Node, v:Person ; v:KNOWS n:b .
n:b a volve:Node, v:Person .
e:k1 a rdf:Statement ; rdf:subject n:a ; rdf:predicate v:KNOWS ; rdf:object n:b ;
    v:since 2020 .
```

### Identity

| Graph | RDF | Default |
| --- | --- | --- |
| node id | subject IRI | `urn:volve:node:<encoded id>` |
| edge id | statement IRI | `urn:volve:edge:<encoded id>` |
| label | object of `rdf:type` | `urn:volve:vocab:<encoded name>` |
| edge type, property key | predicate | `urn:volve:vocab:<encoded name>` |
| id starting `_:` | blank node | |

* A name or id that is already an `http`, `https`, `urn`, `mailto`, `tag`, `did` or
  `file` IRI is used as it is.
* `Vocabulary(labels=..., relations=..., properties=...)` maps short names to existing
  ontologies, for example `{'knows': 'http://xmlns.com/foaf/0.1/knows'}`.
* Blank node labels are not preserved by serialisation, so `_:` ids change on a round trip.
* A node with an explicit `iri` keeps its Volve id in `urn:volve:meta:id`.
* `urn:volve:meta:Node` marks Volve nodes, so a node with no other triple survives.
* Literals use XSD types (`integer`, `double`, `decimal`, `boolean`, `date`,
  `dateTime`; strings are plain).

### Import

`from_rdf` / `loads` turn literals into properties, resource objects into edges, and
`rdf:type` into labels. It **refuses**, rather than silently losing, multi-valued
properties, language tags, other datatypes, ill-typed literals, statements that link to
resources, and IRIs it could not write back. A statement whose triple is not asserted is
skipped with a warning.

Parsing JSON-LD can fetch remote `@context` URLs. Take care with untrusted input.

## SPARQL

`to_sparql(pattern)` builds a `SELECT` with a `WHERE` block and `FILTER`s.
`run_sparql(pattern, rdflib_graph)` runs it. Volve does not implement SPARQL: rdflib
evaluates the query.

**Division of work.** SPARQL finds the matches. Selection, grouping, `DISTINCT`,
ordering and limits are then applied by the same Python code the in-memory executor
uses. This guarantees identical rows, and it means the tests compare two independent
*matchers*, not two independent aggregators. Against a remote endpoint it would transfer
every match.

| Pattern | SPARQL |
| --- | --- |
| label | `?n a <label>` |
| hop | statement pattern plus the plain triple; undirected hops are a `UNION` |
| property in a condition | `OPTIONAL { ?n <p> ?v }`, then `FILTER` |
| Logex tree | `\|\|` and `!` |
| Agex row | one test per position; `o` becomes `BOUND` |
| edge uniqueness, `simple()` | `FILTER(!sameTerm(...))` |
| `~p`, `exists` | `FILTER` with `EXISTS` |
| optional part | `OPTIONAL { ... }` |

**Two modes.** `edges="reified"` (default) has exact property-graph semantics.
`edges="plain"` matches ordinary triples, so it can query RDF that Volve did not write;
it cannot see edge properties and cannot tell parallel edges apart. It raises
`Untranslatable` for what it cannot express.

### rdflib behaviour the translator works around

Found by probing and by differential testing with rdflib 7.6.0. All but item 5, a speed
problem, have regression tests. The generated query is still standard SPARQL, only more
roundabout than a conforming engine would need.

1. Values of unrelated types are ordered (`true < 2`): every comparison has a type guard.
2. `&&` raises on `error && false`: AND is written with `||` and `!`.
3. `isNumeric` of an unbound variable is false instead of an error.
4. A `FILTER`, or a `BIND` of an outer variable, inside a `UNION` branch under `EXISTS`
   loses solutions: the branches bind only a constant flag.
5. A large basic graph pattern is joined as a cartesian product: each hop is its own
   group.
6. The parser overflows on deeply nested expressions: AND/OR chains are flattened. Very
   deeply nested conditions can still hit Python's recursion limit.

### Performance

Measured on random graphs, Windows, Python 3.11. Treat these as orders of magnitude.

| Graph (nodes / edges) | Query | In memory | SPARQL |
| --- | --- | --- | --- |
| 200 / 600 | 3 hops, undirected, from one named node | 1 ms | 0.7 s |
| 1000 / 3000 | 3 hops, undirected, from one named node | 2 ms | 3.1 s |
| 200 / 600 | 3 hops, directed, no filter (5279 matches) | 43 ms | 23 s |

SPARQL here is for interoperability, not speed. The translator starts a query from a node
pinned by `==` or membership; without one, rdflib enumerates every path. For speed on
large graphs, use Neo4j.

## Syntax questions from ideas.py

Each row has a test in
[test_fire_syntax_questions.py](../test/test_fire_syntax_questions.py) unless another file
is named. Line numbers refer to ideas.py.

### Resolved

| Question or sketch | Decision | Why |
| --- | --- | --- |
| `(user:=User)` for variables | `(user:=User())` | a walrus binds the same object to every name |
| `_['x'] := user['x']` names a column | a dict: `{'x': user['x']}` | `:=` on a subscript is a SyntaxError |
| `{*friend['name']}` | `collect(friend['name'])` | unpacking happens before the query runs |
| `len(friend)` | `count(friend)` | `len` must return a number at once |
| `sum(...)` | `sum_(...)` | the builtin iterates at once |
| `x(_)`, `.uniq()` | `x(_)` is DISTINCT | the sketches' own spelling |
| GROUP BY (lines 489-493) | implicit, as in Cypher | no syntax needed |
| arrows (lines 4749-4753) | `['R':]` out, `[:'R']` in, `['R']` either | lines 4767-4769 contradict the legend (test_fire_matching.py) |
| `[:'R':]` for either way | means incoming | Python builds the same slice as `[:'R']` |
| "How do we represent OPTIONAL?" (line 5136) | `+pattern` | `+` marks the nullable side in the SQL sketches |
| trailing `()` as the OPTIONAL marker | rejected | `Label()` means "new variable" |
| `+x` for ascending order as well | both kept | one applies to patterns, one to values |
| `~(a)['R']()['R'](b)` | not exists | works as written |
| `x != (a & b)` (lines 5013-5031) | write `(x != a) & (x != b)` | `&` on variables raises |
| `r:=` on a relationship | `Rel('R')` | needed for edge properties |
| spellings of IN (lines 4387-4421) | `x == {a, b}` | `in` cannot be overloaded this way |
| `match[where][*select]` | works | `select` holds dicts or expressions (test_fire_ideas.py) |
| `p.born > 1990` for "born before 1990" (line 5046) | `p['born'] < 1990` | follows the Cypher (test_fire_ideas.py) |

### Unresolved: these raise

| Sketch | Lines |
| --- | --- |
| variable-length and shortest paths: `[...]`, `[*_]`, `shortestPath` | 4822-4836 |
| attribute access: `u.name`, `_.name` | 4950-4998 |
| `_['name']` meaning "the current row" in a projection | 4721 |
| negated or typed relationships: `r:=~_['ACTED_IN']`, `type(r)` | 4725-4730 |
| one label unpacked into several variables | 4776, 4812 |
| filtering on an aggregate (`WITH ... WHERE`) | 4839-4847 |
| `CREATE` written as a query: `Person('john') \|= ...` | 5033-5041 |

Also untouched: the relational (WATER) join notations (`--`, `-+`, `>>`, `|-`), `|=`
assignment and type coercion such as `Orders |= int(...)`, and union of patterns.

## Experimental

Interfaces here may change.

* **Provenance** (`experimental/provenance.py`): one named graph per source, "which
  source asserted this fact", and queries per source or over the union. An edge asserted
  by two sources is two edges in the union. Sources that disagree on a property make the
  union query raise.
* **SHACL** (`experimental/shacl.py`): a thin wrapper over
  [pySHACL](https://github.com/RDFLib/pySHACL), installed with
  `pip install "volve[shacl]"`. Shapes see the RDF encoding above; edge properties can be
  validated by targeting `rdf:Statement`. As the standard requires, a shape that matches
  no node, or misspells a `sh:` term, passes.

## What is still missing

* Variable-length paths, shortest path, path values, union of patterns.
* `WITH`-style pipelines, filtering on aggregates, arithmetic over aggregates.
* Reading Cypher text: patterns translate to Cypher, not the other way round.
* List properties in the graph itself, which labelled property graphs normally allow.
* GQL, and Cypher databases other than Neo4j.
* Nested optional parts; `exists` over optional variables.
* Create, update and delete through patterns; removal from a graph.
* Multi-valued properties, language tags, timezones, nested values.
* Attribute syntax, and any integration with the WATER (relational) element.
* Query planning: the in-memory matcher uses label sizes only, and SPARQL performance
  depends on rdflib.
* A SPARQL endpoint: `run_sparql` takes an rdflib graph.

## Tests

```bash
pip install -e ".[shacl,neo4j]" pytest
pytest
```

Without the `shacl` extra the SHACL tests are skipped. The Neo4j tests also need a
**disposable** database, which they erase, and are skipped without one:

```bash
docker run -d --rm -p 127.0.0.1:7687:7687 -e NEO4J_AUTH=neo4j/volve-test-only neo4j:community
VOLVE_NEO4J_TEST_URI=bolt://127.0.0.1:7687 VOLVE_NEO4J_TEST_PASSWORD=volve-test-only pytest
```

[test_fire_sparql.py](../test/test_fire_sparql.py) includes a differential test: random
graphs with missing and mixed-type values, and random patterns with optional parts,
negations and arithmetic, must give identical rows from both backends.
[test_fire_cypher.py](../test/test_fire_cypher.py) does the same against Neo4j, with
random selections, aggregates, ordering and limits as well.
[test_fire_matching.py](../test/test_fire_matching.py) checks the matcher against a
brute-force definition.
