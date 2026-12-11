# Symbol-graph query verbs — plan

confidence: INFERRED

## Bounded context

This feature is the **read side of the full extracted symbol graph**.
On this repo: ~17 MB in `symbol-graph.parts/` shards, 12,958 nodes, 38,531 links.
It answers relational questions (`callers-of` … `community`) that the token-overlap **context-query** feature cannot.
Context-query ranks *features by text*. Graph-query walks *edges between symbols*.
It owns no writes, clustering, or LLM.
It reads `features/symbol-graph.json` and optionally `features/graph-communities.json`.

The boundary is one wire-only CLI module plus a domain package, per the CLI/domain rule (`.context/conventions/folder-organization.md`):

- `dummyindex/context/cli/graph.py` (184 lines) — flag parsing, verb dispatch, and exit-code mapping. It imports the domain lazily inside `run()` (`cli/graph.py:20-42`).
- `dummyindex/context/domains/graph_query/` — the engine, as a package.

**Why a package:** a domain that outgrows one file follows the domain-split convention (`folder-organization.md`).
A single file would hold ~1,100 lines, and `verbs.py` alone is 477. The repo's file-size norm caps modules well below that.
The split keeps closed alphabets, models, errors, and behavior in canonical homes.
Privacy is the package boundary: `__init__.py` re-exports the entire public surface (`__init__.py:41-70`).
No filename carries an underscore.

File map:

- `constants.py` (16 lines) — tunables (`DEFAULT_LIMIT=20`, `DEFAULT_DEAD_CODE_LIMIT=50`, `DEFAULT_IMPACT_DEPTH=2`, `DEFAULT_NEIGHBOR_HOPS=1`, `MAX_CANDIDATES_LISTED=10`, `DOCSTRING_CLIP_CHARS=120`) and wire vocabulary (`FILE_TYPE_RATIONALE`/`FILE_TYPE_CODE`, `COMMUNITIES_ARTIFACT`, `SCHEMA_VERSION=1`).
- `enums.py` — closed alphabets: `GraphRelation` (the artifact's seven relations), `DEPENDENCY_RELATIONS`, `GraphVerb`, `EdgeDirection`.
- `errors.py` — typed hierarchy rooted at `GraphQueryError`. Artifact errors carry the path. Resolution errors carry the query, plus cited candidates.
- `models.py` — frozen `GraphRow`/`GraphQueryResult` (wire via `to_dict`, optional-means-absent via `_put`, `models.py:12-15`) and the `SymbolGraph` carrier.
- `load.py` — artifact → `SymbolGraph` (see below).
- `resolve.py` — user string → node id (id / bare name / `path:name` suffix / prefix).
- `verbs.py` — the seven verbs and row/result helpers. `_result` clips to `max(1, limit)`, so a domain caller can never request zero rows (`verbs.py:95`).
- `render.py` — `render_markdown` / `render_json` off one model. Neither re-derives state. Both drop trailing rows until markdown and JSON each fit `max_bytes`. The default is 16,000 and the bounds are 512 to 65,536. They then set `truncated` (`render.py:55-78`).

Tests pin both halves: `tests/context/domains/test_graph_query.py` (synthetic fixture) and `tests/context/cli/test_graph_command.py` (dispatch contract plus read-only smoke on this repo's real artifact, `test_graph_command.py:183-207`).

## Load path (the wire subtlety)

`features/symbol-graph.json` is written by `context/build/graph.py:25-29` as an **undirected** NetworkX node-link export.
Links live under `links`.
NetworkX normalises `source`/`target` on undirected graphs.
So the true direction of every link rides in its `_src`/`_tgt` attributes: `_src calls _tgt`, `_src rationale_for _tgt`.
The loader reads **only those** (`load.py:1-8,107-119`).
It builds a directed `nx.MultiDiGraph`, because parallel edges of different relations between one pair are real (`contains` + `calls`).
The unit fixture scrambles `source`/`target`, so a loader that reads the wrong keys fails (`test_graph_query.py:57-71`).

Loading is defensive, not fatal.
Malformed links, and links referencing unknown nodes, are skipped (`load.py:107-118`).
A missing file, invalid JSON, a non-node-link payload, or a bad ambiguity placeholder raises the typed artifact errors (`load.py:61-100`).
Docstrings are extracted at load time into a side table: `symbol id → rationale node's label text`.
It attaches only when the rationale node and its symbol share a `source_file`. When several attach, the lowest rationale node id wins (`load.py:120-135`).
`repo_root = context_dir.parent` (`load.py:76`).
All citations are relativized against it once, at load (`load.py:24-41`).

## Dead-code derivation

`DEPENDENCY_RELATIONS = {calls, uses, imports_from, inherits}` (`enums.py:23-30`) — incoming edges of these relations mean "someone depends on this symbol".
A code node (`file_type == "code"`) is dead iff it has **zero** incoming edges among them (`verbs.py:333-361`).
The structural relations are deliberately excluded:

- `contains`: a file containing a function does not use it.
- `method`: a class owning a method does not call it.
- `rationale_for`: a docstring is not a caller.

`inherits` **does** count. A subclass is a real dependent of its base.
Rows sort by `(source_file, line, node id)` (`verbs.py:364-374`). Output stays stable across runs.
A candidate of an `ambiguity` placeholder is never reported dead (`verbs.py:338-346`).
`impact` walks the same relation set in reverse (`verbs.py:192-225`).
`community` ranks members by total in+out dependency degree (`verbs.py:407-413`).

## Forward-compat with the dispatch extractor (A4)

Dead-code precision is exactly the extractor's.
The A4 fix, `pipeline/extract/python_dispatch.py`, emits real `calls` edges for enum-keyed dispatch-dict values.
It also emits `imports_from` edges for function-body imports.
Those edges are graded `INFERRED` / score 0.8 (`python_dispatch.py:1-24`).
Every verb re-derives from edges at query time.
So those edges flow through with **zero change in this package** (`verbs.py:1-6`).
The live artifact already carries 8,887 `INFERRED` `calls` edges.
The same posture covers `features/graph-communities.json`, A2 output written by `rollup_communities` (`context/domains/features/communities.py:88`).
`community` reads it defensively and works with or without it (`verbs.py:428-458`).

## Dependencies

**Upstream (this feature reads their output):**

- `context/build/graph.py` writes `symbol-graph.json`, refreshed by `rebuild --changed` via `context/build/enriched_refresh.py`.
- `pipeline/extract/` (incl. `python_dispatch.py`) determines edge recall.
- `analysis/cluster.py` (Leiden) supplies the per-node `community` ints.
- `rollup_communities` writes the `graph-communities.json` cards that the `community` verb's slug lookup reads. The artifact is **optional**. An absent or unreadable artifact degrades to int-or-symbol resolution (`verbs.py:436-441`).
- `cli/common.py` — `parse_path_and_root` / `resolve_context_root` / `usage_error` (`cli/graph.py:13,44,113`).

**Downstream (consumers):**

- Only `cli/graph.py` consumes this package.
- Agents consume the CLI/markdown/JSON contract, never the internals.
- The contract is documented in the `graph` help slice owned by cli-dispatch (`cli/help.py:273-299`).

**Cycles:** none. Intra-package imports run strictly `constants/enums/errors → models → load → resolve → verbs`, with `render` off to the side (`enums` + `models` only).

## Decisions (decided X because Y)

- **Decided to read `_src`/`_tgt` and never `source`/`target`** because the undirected node-link export normalises the latter.
  Direction is the entire product: callers vs. callees.
  The scrambled-fixture tests make a regression fail loudly (`test_graph_query.py:4-8,57-71`).
- **Decided empty-is-an-answer exit-code semantics** because zero callers is a *finding*, not a failure.
  It is what `dead-code` hunts for: exit 0.
  Whereas "no path" / "empty community" mean nothing to answer: exit 1 (`cli/graph.py:3-7,182-183`).
- **Decided dead-code counts only dependency relations** because structural membership (`contains`/`method`) keeps everything trivially "alive".
  `rationale_for` is documentation, not usage.
  `inherits` stays in because a subclass genuinely depends on its base (`enums.py:23-30`, pinned by `test_dead_code_is_purely_graph_driven`).
- **Decided the community card carries no partition int** (A2 wire shape) because raw Leiden ids renumber between runs.
  A card's identity is its slug and its *members*.
  The int the verbs filter on is recovered from the first card member still present in the loaded graph.
  Stale member ids are skipped rather than failing the card (`verbs.py:377-477`).
  The test builds its fixture with the **real** `rollup_communities`.
  So a synthetic `community` key can never false-green a reader (`test_graph_query.py:497-530`).
- **Decided docstring attachment happens once at load, lowest-rationale-id-wins** because query-time answers must be deterministic and cheap.
  The side table costs one pass over the links (`load.py:105,120-135`).
- **Decided every hop/row annotation is picked by lexicographic minimum** because multigraph edge iteration order is not a contract.
  `_edge_between` sorts `(relation, direction, site)` (`verbs.py:228-244`).
  `impact`/`neighbors` keep the min relation per node (`verbs.py:213-216,305-319`).
- **Decided the domain import is lazy inside `run()`** so `dispatch --help` paths stay import-light.
  NetworkX is only paid for when a graph verb runs (`cli/graph.py:20-42`).

## Open questions

- **No load cache.** Every invocation re-parses the full artifact (~1.1 s on this repo — see concerns).
  Acceptable for one-shot interactive use. An agent looping over verbs pays it per call.
  There is no store so far. Revisit only with evidence.
- **The dead-code note is static** (`verbs.py:355-360`).
  It still says "until those edges are extracted" although the A4 extractor has landed.
  Overstatement is harmless on a fresh artifact. It could become conditional on observing `INFERRED` dispatch edges.
- **`community` ranks by total (in+out) dependency degree** (`verbs.py:407-413`).
  Whether in-degree alone reads better as "importance" is untested.
