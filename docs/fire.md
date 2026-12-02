# FIRE: backends and reference

The syntax and semantics of FIRE are described in [fire_doc.py](fire_doc.py), and a runnable
example is [examples/friends.py](../examples/friends.py). This file holds the notes on the
backends: Neo4j, RDF and SPARQL.

| Module | Contents | Needs |
| --- | --- | --- |
| `volve.fire` | graph, patterns, in-memory executor | nothing |
| `volve.fire.cypher` | translation to Cypher; running and loading on Neo4j | nothing to translate; the Neo4j driver (`volve[neo4j]`) to connect |
| `volve.fire.rdf` | RDF import and export, Turtle, JSON-LD | rdflib |
| `volve.fire.sparql` | translation to SPARQL, execution | rdflib |
| `volve.fire.experimental.provenance` | named graphs per source | rdflib |
| `volve.fire.experimental.shacl` | SHACL validation | pySHACL (`volve[shacl]`) |

## Cypher and Neo4j

The in-memory graph is a labelled property graph with Cypher-like semantics.
`volve.fire.cypher` runs the same patterns in a real database. In the snippet below, `g` and
`query` are the ones from [fire_doc.py](fire_doc.py).

```python
import neo4j
from volve.fire.cypher import load, read_graph, run_cypher, to_cypher

with neo4j.GraphDatabase.driver(uri, auth=auth) as driver, driver.session() as session:
    load(g, session)                  # one transaction; refuses node or edge ids already present
    rows = run_cypher(query, session) # as query(), apart from the differences listed below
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

**Exact and plain.** By default (`exact=True`) rows come back in the order the in-memory
executor gives, which needs extra sorting. `exact=False` writes plainer Cypher and lets the
database choose the order of unordered results, including which rows a `LIMIT` keeps and
which of two equal values (`1` and `1.0`) stands for a group. With the default, a query
that returns, groups or collects many rows sorts every match in the database; use
`exact=False` for large results.

**Existing databases** work: nodes and edges without a Volve id use the database's element
id, and list properties are returned as lists. `read_graph` refuses list properties.

### Where Neo4j differs from FIRE

Checked against Neo4j 2026.10.2. For the expressions in this table, `run_cypher` writes the
query so that the database behaves like FIRE. If you write Cypher by hand, expect the middle
column.

| Expression | Neo4j | FIRE |
| --- | --- | --- |
| `7 / 2` | `3` | `3.5` |
| `1 / 0` | error (floats give infinity) | null |
| `'a' + 1` | `'a1'` | null |
| `null IN []` | `false` | unknown |
| `ORDER BY` over mixed kinds | dates, strings, booleans, numbers | booleans, numbers, strings, dates |

These differences remain, with `run_cypher` too:

* `least` and `greatest` (Cypher's `min` and `max`) over values of different kinds return a
  value in Neo4j and raise in memory.
* Integers are 64-bit in Neo4j and unlimited in memory. A longer constant or stored value
  is refused, arithmetic that overflows is an error, and a `total` past 64 bits comes back
  as an approximate float.
* `total` and `avg` of floats: memory adds exactly (`math.fsum`), Neo4j one value at a
  time, so results can differ in the last digits, or more (`1e16 + 1.0 + 1.0`). Where the
  sum overflows, memory raises `OverflowError` and Neo4j returns infinity.
* `<`, `<=`, `>` and `>=` on stored strings compare UTF-16 code units in Neo4j, so
  characters above U+FFFF compare differently. `ORDER BY`, `least` and `greatest` agree.
* Arithmetic that overflows to infinity can then give NaN (`inf - inf`), which `least`
  and `greatest` treat differently.

Not translatable: `Decimal` values (Neo4j has no decimal type), integers beyond 64 bits,
arbitrary Python Pods, `least`/`greatest`/`total` of a node or edge, the property names
`_volve_id` and `_volve_iri` (Volve keeps its ids and node IRIs there), and names
containing a backslash (Neo4j expands `\uXXXX` even inside quoted names, which would let a
name inject Cypher).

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
* Two names or ids never share an IRI. A spelling that would be read back as another is
  refused: `urn:volve:vocab:K` where `K` means the same IRI.
* `urn:volve:meta:Node` marks Volve nodes, so a node with no other triple survives.
* Literals use XSD types (`integer`, `double`, `decimal`, `boolean`, `date`,
  `dateTime`; strings are plain).

### Import

`from_rdf` / `loads` turn literals into properties, resource objects into edges, and
`rdf:type` into labels. It **refuses**, rather than silently losing, multi-valued
properties, language tags, other datatypes, ill-typed literals, statements that link to
resources, statements about a property or `rdf:type` triple, dates with a timezone, times
finer than a microsecond, and IRIs it could not write back. A statement whose triple is not
asserted is skipped with a warning.

rdflib trims a date's timezone and the extra digits while it parses. `loads` parses without
that, so that they are refused; `from_rdf` cannot see them in a graph you parsed yourself,
unless `rdflib.NORMALIZE_LITERALS` was False. `loads` changes that global setting while it
parses, so rdflib parsing on another thread at that moment keeps literals as written too.

Parsing JSON-LD can fetch remote `@context` URLs. Take care with untrusted input.

## SPARQL

`to_sparql(pattern)` builds a `SELECT` with a `WHERE` block and `FILTER`s.
`run_sparql(pattern, rdflib_graph)` runs it. Volve does not implement SPARQL: rdflib
evaluates the query.

**Division of work.** SPARQL finds the matches. Selection, grouping, `DISTINCT`,
ordering and limits are then applied by the same Python code the in-memory executor
uses, so the tests compare two independent *matchers*, not two independent aggregators.
Against a remote endpoint it would transfer every match.

**Known limit.** rdflib multiplies integers and decimals to 28 digits, so a longer integer
product is rounded there, while memory keeps integers exact.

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
7. `\uXXXX` is expanded across the whole query, inside strings too: a backslash in a string
   is written `\u005C\u005C`.
8. Raw tabs in the query become spaces: a tab in a string is written `\t`.
9. `*` and `/` are computed in `Decimal` unless the right operand is a double: operands are
   cast or rearranged.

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

## Experimental

Interfaces here may change.

* **Provenance** (`experimental/provenance.py`): one named graph per source, "which
  source asserted this fact", and queries per source or over the union. An edge asserted
  by two sources is two edges in the union. Sources that disagree on a property make the
  union query raise. `add` stores all of a graph or nothing.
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
brute-force definition. [test_fire_regressions.py](../test/test_fire_regressions.py) pins
bugs found after the first version.
