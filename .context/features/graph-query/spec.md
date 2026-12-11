# Symbol-graph query verbs — spec

confidence: INFERRED

## Intent

Answer the relational questions token-overlap retrieval cannot: who calls this, what breaks if I change it.

`dummyindex context graph <verb>` runs seven bounded query verbs over `features/symbol-graph.json`.
The verbs use no database, no LLM, and no new store. The artifact loads read-only into a directed multigraph.
Every answer is bounded, deterministically ordered, and cited `path:line` (`dummyindex/context/domains/graph_query/__init__.py:1-8`).
Docstrings ride along from co-located `rationale_for` nodes, so an answer needs no follow-up read (`load.py:120-135`, `verbs.py:52-81`).

The CLI is wire-only. It parses flags, calls the domain, prints, and returns an exit code (`dummyindex/context/cli/graph.py:1-7`).
The `graph --help` slice, owned by cli-dispatch (`dummyindex/context/cli/help.py:273-299`), is pinned to list every verb (`tests/context/cli/test_graph_command.py:30-47`).

## User-visible behavior

`dummyindex context graph <callers-of|callees-of|impact|path|neighbors|dead-code|community> [SYMBOL] [SYMBOL2] [--limit N] [--depth N] [--hops N] [--json]` (usage string, `cli/graph.py:79-83`).

- **The seven verbs** (closed alphabet `GraphVerb`, `enums.py:33-44`; arity table `cli/graph.py:93-101`):
  - `callers-of SYMBOL` — direct incoming `calls` edges: who calls this, and where (`verbs.py:114-124`).
  - `callees-of SYMBOL` — direct outgoing `calls` edges (`verbs.py:127-137`).
  - `impact SYMBOL` — transitive dependents: reverse walk over dependency edges (`calls`/`uses`/`imports_from`/`inherits`), capped at `--depth` (default 2) (`verbs.py:192-225`).
  - `path SYMBOL SYMBOL2` — shortest undirected chain between two symbols, each hop annotated with its relation, direction, and site. `rationale_for` edges never route (`verbs.py:247-285`).
  - `neighbors SYMBOL` — every node within `--hops` (default 1) over any relation except `rationale_for`, both directions (`verbs.py:288-330`).
  - `dead-code` — code nodes with zero incoming dependency edges (`verbs.py:333-361`). Structural relations (`contains`/`method`/`rationale_for`) never count.
  - `community KEY` — members of one Leiden community, ranked by dependency degree (`verbs.py:377-404`).
  - `KEY` is a community int, a slug/name from `features/graph-communities.json`, or any symbol form. A symbol form falls back to that symbol's own community.
- **Bounded output** — results clip rows to `--limit` (default 20; `dead-code` default 50). They keep the pre-truncation `total` and a `truncated` flag. Markdown shows `N of M row(s) (truncated by row or byte budget)` (`verbs.py:89-108`, `constants.py:7-8`, `render.py:27-28`).
- **Byte budget** — both renderers drop trailing rows until markdown and JSON each fit 16,000 bytes, then set `truncated`. A subject over budget raises `ValueError`, and the CLI exits 2 (`render.py:55-78`, `cli/graph.py:177-181`).
- **`file:line` citations** — every row cites its repo-relative definition site (`src/app.py:L10`). Edge-backed rows also cite the edge's site (`at src/app.py:L14`). Missing data degrades to `L?` / `?`, never an omitted row (`load.py:24-49`, `render.py:36-51`).
- **Docstring attachment** — a symbol's `rationale_for` neighbor text attaches to its subject line and rows. The text is flattened and clipped to 120 chars. The lowest rationale node id wins when several attach (`load.py:120-135`, `verbs.py:36-42`, `constants.py:12`).
- **Symbol resolution** — a symbol operand is tried in order (`resolve.py:54-116`):
  - Exact node id (`app_main`).
  - Case-insensitive bare name (`helper`, `run`, `app.py`). Callable labels reduce to the bare name. Classes and modules keep the whole label.
  - `path:name` suffix (`cli/common.py:resolve_context_root`), matched on a path boundary, backslash-tolerant.
  - Finally, an unambiguous prefix of a node id or bare name.
  Rationale nodes are never lookup targets (`resolve.py:25-31`).
- **Ambiguity listing** — several matches raise `AmbiguousSymbolError`. The CLI prints `error: ambiguous symbol 'X': N candidates`, then up to 10 candidates (`id — label (path:Lnn)`) and `… and K more` (`cli/graph.py:166-172`, `resolve.py:45-51`, `constants.py:11`).
- **Ambiguity nodes** — the artifact can hold `file_type: "ambiguity"` placeholders for call targets the extractor could not resolve. A placeholder with under two known candidates, or with a source citation, fails the load (`load.py:82-100`). Naming one raises `AmbiguousSymbolError` (`resolve.py:66-80`). Its row lists up to 10 candidates (`verbs.py:52-81`, `render.py:46-50`). `callers-of` and `callees-of` note placeholders that may reach the subject (`verbs.py:173-187`). `dead-code` skips every placeholder candidate, so an unknown target never proves zero callers (`verbs.py:338-346`).
- **Flags** — `--limit`/`--depth`/`--hops` accept `--flag N` and `--flag=N`. A non-integer or `< 1` value is a usage error, exit 2 (`cli/graph.py:54-71`). `--depth` applies only to `impact`, and `--hops` only to `neighbors` (`cli/graph.py:108-111`). Unknown flags are rejected (`cli/graph.py:73-74`). `graph` takes no positional path (`cli/graph.py:44`).
- **`--json`** — emit `render_json` instead of the default `render_markdown` (`cli/graph.py:52-53,178`; `render.py:73-78`). Optional row fields are absent, never `null` (`models.py:12-15,43-49`).
- **Exit codes** (`cli/graph.py:3-7`):
  - `0` — the query was answered. A valid *empty* answer counts, because zero callers is what `dead-code` hunts for.
  - `1` — nothing to answer: unknown or ambiguous symbol, no path between the endpoints, empty community (`cli/graph.py:166-183`).
  - `2` — usage error, or no `features/symbol-graph.json` (with a `run \`dummyindex ingest\`` hint) / invalid artifact / output over budget (`cli/graph.py:113-125,181`).

## Contracts

Public surface re-exported from `dummyindex/context/domains/graph_query/__init__.py:41-70`:

- Verbs — `callers_of(graph, node_id, *, limit=20)`, `callees_of(...)`, `impact(graph, node_id, *, depth=2, limit=20)`, `path_between(graph, a_id, b_id, *, limit=20)`, `neighbors(graph, node_id, *, hops=1, limit=20)`, `dead_code(graph, *, limit=50)`, `community(graph, key, *, limit=20)`. Each returns `GraphQueryResult`.
- `load_symbol_graph(context_dir: Path) -> SymbolGraph` — raises `GraphArtifactMissingError` / `GraphArtifactInvalidError` (typed, path-carrying), read-only (`load.py:52-143`, `errors.py:12-26`).
- `resolve_symbol(graph: SymbolGraph, query: str) -> str` — raises `AmbiguousSymbolError` (with `.candidates` + `.total`) / `UnknownSymbolError` (`resolve.py:54-116`, `errors.py:29-44`).
- `render_markdown(result, *, max_bytes=16_000) -> str` / `render_json(result, *, max_bytes=16_000) -> str` (`render.py:73-78`).
- Frozen models, both `to_dict()` with optional-means-absent (`models.py:19-78`):
  - `GraphRow` (node_id, label, citation, community, depth, optional relation/direction/site/docstring/resolution; `candidates` and `candidate_total` only when `resolution` is `ambiguous`).
  - `GraphQueryResult` (schema_version, verb, args, subject, total, truncated, rows, optional note).
- `SymbolGraph` is the loaded-artifact carrier, not a wire model (`models.py:82-94`).
- Errors rooted at `GraphQueryError` (`errors.py:8-9`); enums `GraphRelation`, `GraphVerb`, `EdgeDirection`, and `DEPENDENCY_RELATIONS` (`enums.py`).
- `SCHEMA_VERSION = 1` carried on every result (`constants.py:5`, `verbs.py:100`).
- CLI entry `run(args: list[str]) -> int` (`cli/graph.py:19`), registered under `ContextSubcommand.GRAPH` (`tests/context/cli/test_graph_command.py:25-26`).

Pinned by `tests/context/domains/test_graph_query.py` (a fixture that scrambles `source`/`target`) and by `tests/context/cli/test_graph_command.py` (wire contract plus a read-only smoke on this repo's artifact).

## Examples

```
$ dummyindex context graph callers-of lib.py:util
# graph callers-of lib_util

Subject: `util()` `lib_util` — src/lib.py:L5 (community 1)

_1 of 1 row(s)._

- `main()` `app_main` — src/app.py:L10  [depth 1, ←calls, at src/app.py:L14]
```

```
$ dummyindex context graph dead-code --limit 2
# graph dead-code

_2 of 7 row(s) (truncated by row or byte budget)._
_graph-driven precision: symbols reached only via dispatch-dict values or function-body imports may be false positives until those edges are extracted_

- `app.py` `app_py` — src/app.py:L1
- `main()` `app_main` — src/app.py:L10
```
