# Research: Volve before FIRE

What the repository contained before this branch, checked against the code on
2026-11-30. The design of what was added is in [docs/fire.md](docs/fire.md).

## Branches

| | `main` | `dev` |
| --- | --- | --- |
| commits | 37 | 43 |
| only here | 1 (`39eac86`, the merge of PR #3) | 7 |

* PR #3 already merged `dev` up to `3da5beb` into `main` (file split into `air/` and
  `earth/`, docs, examples).
* The 7 commits only on `dev` are Ryan Rashidian's, dated 2026-11-28 18:18 to 18:41
  -0800 (29 November UTC): pytest path setup, `.gitignore`, `test/wildcard.py` moved to
  `docs/oh_matching.py`, the first test (`test/test_agexes.py`), top-level imports, the
  data import in `nest.py`, and `...` replacing `*o` in Agex.
* This branch is based on `dev`.

## What exists

| Piece | What it does |
| --- | --- |
| `air/logex.py` | `Logex` tree with `And`, `Or`, `Not`; evaluates one value |
| `air/pod.py` | `Pod`: one closure as a Logex leaf |
| `air/nom.py` | `Nom` (`_`): builds Pods for `<`, `<=`, `>`, `>=` only |
| `air/agex.py` | `Agex`: positional pattern over one list, with `o` and `...` |
| `air/oh.py` | `o`: equal to anything that is not `None`; not a bound variable |
| `earth/nest.py` | `Indexer`, `IndexPath`, `MultiDimensional`: nested dict and list indexing |
| `volve.py` | an empty placeholder class |
| `docs/specs.py` | the four elements: AIR (logic), FIRE (graph), EARTH (tree), WATER (relational) |
| `docs/ideas.py` | the design notebook (not valid Python) |

## What did not exist

| Claim checked | Result |
| --- | --- |
| FIRE is only a design | **Confirmed.** `src/volve/` had only `air/` and `earth/`. |
| No RDF or SPARQL | **Confirmed.** No match for rdflib, sparql, rdf, turtle, json-ld, shacl or triple store in `src`, `docs`, `test`, `examples` or `pyproject.toml`. |
| No graph structure | **Confirmed.** `User`, `Customer`, `Order` are undefined everywhere. |
| No query parser or backend | **Confirmed.** |
| No IRIs, datatypes, named graphs, provenance, SHACL or OWL | **Confirmed.** |
| Nothing binds a variable across steps | **Mostly, with one exception** (below). |

### The exception: a witness prototype in `regex.py`

Lines 51-259 of `air/regex.py` are a small working Datalog-style engine: `Var`, a `Truth`
that holds sets of bindings and joins them on `&`, and a `Predicate` over a fact table.
Run on its own, `grandma(X, Z, Y=o)` binds the middle generation across two predicates
and returns `[{'o': 'Mark'}]`.

It cannot be imported (the file is a syntax error), knows nothing of graphs, and has no
cycle rule or aggregation. FIRE uses backtracking search instead, but this is the
closest prior art in the repository, and the file is left as it was.

## Library hygiene

`from volve import ...` failed on **every** supported Python, on both branches.

| | `main` | `dev` |
| --- | --- | --- |
| Python 3.11, 3.12, 3.13 | `NameError: name 'Logex' is not defined` (`logex.py:22`) | same |
| Python 3.14 | `ModuleNotFoundError: No module named 'trees'` (`nest.py:11`) | `ImportError: attempted relative import beyond top-level package` (`nest.py:11`) |
| tests | none collected by pytest | collection error, so the one test could not run |
| undefined names | `__all__` lists `Nom` without importing it; `Oh.__getitem__` calls `volve` | fixed |

Also, on both branches:

* `earth/nest.py` runs demo code on import. With the import repaired it still fails:
  `G[:, 'score']` slices a dict, and `space_services` is never defined because
  `space_services.json` is not in the repository.
* `air/regex.py`: `SyntaxError` (a `__future__` import in mid-file), and imports of
  `example_package_chasemolenaar` and `volve.example`, which do not exist.
* `air/_keyword_bool.py`: `SyntaxError` at line 162.
* `examples/primefinder.py` is a syntax error; `examples/tictactoe.py` imports a module
  `agex` that does not exist.
* `dist/` holds a committed wheel that predates the package split (`volve/nest.py`,
  `volve/example.py`, no `air/`). `src/volve.egg-info/` is committed too.

Fixed on this branch: the two import failures and the import-time demo code. Not touched:
the two scratch modules, the two examples, `dist/` and `egg-info`.

## AIR and EARTH quirks, found and not changed

Each is pinned by a `test_quirk_*` test in `test/test_air_earth.py`, so a fix is a
deliberate change.

1. `Agex([1, 2]) == [1, 2]` is `False` (without `o` or `...` it compares identities).
2. `18 <= _ < 65` silently becomes `_ < 65`.
3. `_ == 1` is a plain `False`, not a Pod.
4. `Indexer()['v'] < 5` builds the condition `x > 5`.
5. `MultiDimensional` follows an `IndexPath` and ignores its condition.
6. A tuple inside a key list is appended twice: `[1, None, 2]`.
7. Slicing a dict raises.

Not pinned, also observed: `'x' in Indexer()['v']` is always true, and `o` is unhashable.

## How close the ideas.py graph sketches were

**None ran as written.** `ideas.py` is 5,355 lines on both branches. The graph material
starts at line 4707 (Neo4j queries), with Pypher at 4880, friends-of-friends at 4927, and
the SQL / Cypher / Volve comparison at 5077; the OPTIONAL question is at line 5136.

| Sketch | Lines | Valid Python? | Needed | Now |
| --- | --- | --- | --- | --- |
| Chocolade buyers | 5091-5093 | yes | `c:=Customer()` only | runs |
| born filter, order, limit | 5046 | yes | `p['born']`; `<`, not `>` | runs |
| co-actors of both | 4812-4814 | yes | two variables, `Person()`, `(_)` for `.uniq()` | runs |
| `match[where][*select]` | 4937-4945 | yes | `User()`, a dict, `collect` | runs |
| co-co-actor recommendation | 4733-4781 | partly (4756 has an unterminated string) | own variables; legend arrows | runs |
| `common_friends` | 4963-4970 | no: `:=` on a subscript | a dict | runs |
| OPTIONAL friend count | 4904, 4924, 5063 | no: `:=` on a subscript | a dict, `count`, `+` | runs |
| Northwind OPTIONAL totals | 5138-5141 | no: `:=` on a subscript | `+`, `Rel`, `sum_` | runs |
| name and born | 4720 | no: unbalanced bracket | call to project | runs |
| shortest path | 4829-4836 | yes | variable-length paths | not implemented |
| 10+ movies | 4844-4847 | yes | filtering on aggregates | not implemented |
| `NOT ACTED_IN` | 4729-4730 | yes | negated relationship types | not implemented |
| `CREATE` | 5038-5041 | no | writes | not implemented |

The deepest blocker was not syntax but Python itself: `(user:=User)['FRIENDS_WITH'](friend:=User)`
binds one object to both names, so `friend != user` cannot mean anything. Calling the
label, `User()`, is the smallest change that gives each name its own variable.
