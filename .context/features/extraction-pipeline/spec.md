# extraction-pipeline — spec

`confidence: INFERRED`

## Intent

This feature is the deterministic backbone of dummyindex. It turns source files into a structural symbol graph. No LLM call is made.

It parses each file with tree-sitter to find classes, functions, methods, imports, and call sites. It resolves a subset of references across files. It caches each file result by content hash, so a rerun parses only changed files. It groups the graph into communities with seeded NetworkX-Louvain. It writes the graph as byte-stable JSON. It also derives a PageRank seed rank and a community roll-up.

Determinism is first-class. The same inputs give the same node IDs, the same community IDs, and the same bytes in `symbol-graph.json`.

## User-visible behavior

**Extraction.**

- `extract(paths)` sends each file to a language extractor by extension (`dummyindex/context/pipeline/extract/__init__.py:71-105,111-329`). It returns `nodes`, `edges`, `file_status`, `file_bytes`, and two zero token counts (`dummyindex/context/pipeline/extract/__init__.py:322-329`).
- An unsupported extension adds an empty result and a `file_status` entry with state `unsupported` and a reason (`dummyindex/context/pipeline/extract/__init__.py:158-164`). `dummyindex/context/build/coverage.py:50-53` reads that state into the coverage map. The skip is recorded and not silent.
- A parse error stays in its file. The entry gets state `pending` and the error text. The result is not cached and has no nodes or edges (`dummyindex/context/pipeline/extract/__init__.py:173-181`). The batch never aborts.
- Node IDs are stable lowercase slugs from `_make_id` (`dummyindex/context/pipeline/extract/common.py:15-19`). The same symbol gets the same ID on every run and machine.
- Python `from .x import Y` becomes a class-level `uses` edge (INFERRED) (`dummyindex/context/pipeline/extract/resolve.py:19-152`). Java `import a.b.C;` becomes a file-level `imports` edge (`dummyindex/context/pipeline/extract/resolve.py:155-239`).
- Calls that stay unresolved in a file match a global label index (`dummyindex/context/pipeline/extract/__init__.py:282-318`). A label claimed by two distinct nodes is ambiguous and is skipped. The pass never binds to the last node it saw.
- A narrow **dispatch-idiom post-pass** adds two edge kinds (`dummyindex/context/pipeline/extract/python_dispatch.py:413-470`). An enum-keyed dict literal whose value names a known symbol gives a `calls` edge from the enclosing scope. A function-body `from X import Y` gives an `imports_from` edge. All new edges are INFERRED with score 0.8 (`dummyindex/context/pipeline/extract/python_dispatch.py:24`).
- The pass favors precision. A `module.attr` value resolves only when the object name is import-bound in the same file. A `(module stem, name)` key claimed by more than one source is skipped (`dummyindex/context/pipeline/extract/python_dispatch.py:62-86`).
- A failure in a resolver degrades to a logged warning and never aborts `extract` (`dummyindex/context/pipeline/extract/__init__.py:195-216,252-281`).

**Single-read invariant (P2).** One `extract` call reads each source file once. `extract` opens one `build_read_cache()` (`dummyindex/context/pipeline/extract/__init__.py:147`). The hash read, the extractor read, the rationale post-pass, and the cross-file re-parse all use `read_source_bytes` (`dummyindex/context/pipeline/io/cache.py:62-110`). `file_bytes` carries those bytes to the textual-reference pass, which decodes them and does not read disk again (`dummyindex/context/pipeline/build/references.py:156-168`).

**File collection.** `collect_files(target, *, follow_symlinks=False, root=None)` returns sorted paths (`dummyindex/context/pipeline/extract/__init__.py:332-390`). It takes its extension set from the `_DISPATCH` table, so it finds every language that `extract` handles (`dummyindex/context/pipeline/extract/__init__.py:337`). With `follow_symlinks=True`, a leaf whose real path leaves the containment root is dropped at emission (`dummyindex/context/pipeline/extract/__init__.py:362-387`). The filter runs before any read. It acts at walk time only. A swap after the walk is a known residual.

**Per-file cache.**

- The key is the SHA256 of the content, with no path part (`dummyindex/context/pipeline/io/cache.py:140-154`). A move or a different working directory still hits.
- For `.md` files, YAML frontmatter is stripped before the hash. The closing fence is a bare `---` line (`dummyindex/context/pipeline/io/cache.py:23-25,124-137`).
- `load_cached` returns a miss for a corrupt or foreign-shaped entry. The caller then re-extracts and never merges (`dummyindex/context/pipeline/io/cache.py:348-394`). A hit refreshes the entry mtime (`dummyindex/context/pipeline/io/cache.py:392-393`).
- `save_cached` writes through a unique temp file and swallows an `OSError`, so a locked disk costs one re-extraction (`dummyindex/context/pipeline/io/cache.py:177-207,397-416`).
- **Pruning.** The outermost `build_read_cache()` block ends with `prune_cache` for each cache dir it touched (`dummyindex/context/pipeline/io/cache.py:61-91`). It deletes entries older than 30 days by mtime, then the oldest entries while the total passes 64 MiB. It also removes orphan temp files older than one day (`dummyindex/context/pipeline/io/cache.py:39-52,215-282`). It spares every entry that the build hit or wrote, so the byte cap is soft for a large build. The spare time is the build start minus `_SPARE_CLOCK_SLACK_SECONDS` (2 s), because file clocks are coarse (`dummyindex/context/pipeline/io/cache.py:49-52,86-91`).
- **Clock slack.** File times come from a coarser clock than `time.time()`. Linux before 6.13 stamps a file up to one tick late. FAT rounds to 2 s. The slack keeps the build's own entries safe.
- **Version scope.** `scope_cache_to_version` deletes entries that another package version wrote and then rewrites the `extraction-version` stamp (`dummyindex/context/pipeline/io/cache.py:303-345`). `dummyindex/context/build/upgrade.py:560-566` calls it. The same upgrade deletes the retired scratch paths `cache/evolution`, `cache/native` and `cache/evidence-sources.json` (retired in 0.40.0) with no backup (`dummyindex/context/build/upgrade.py:294-297,323-326`).
- `cache_dir` honors a trusted in-process override without checks. It confines the `DUMMYINDEX_CACHE_DIR` variable to the repo root and ignores an outside value (`dummyindex/context/pipeline/io/cache.py:157-174`).

**Clustering.** `cluster(G)` returns `{community_id: [node_ids]}` (`dummyindex/context/analysis/cluster.py:80-125`). The partition is seeded with `_RANDOM_SEED = 42`. IDs re-index by `(-size, smallest member)`, so community 0 is the largest. A community above 25% of the graph, with at least 10 nodes, gets a second pass. The committed `community` field comes from NetworkX-Louvain only (`dummyindex/context/analysis/cluster.py:32-45,67-73`). Leiden stays available for off-path use (`dummyindex/context/analysis/cluster.py:48-64`).

**Graph storage.** `to_json(G, communities, output_path, *, max_file_bytes)` adds `community`, `norm_label`, and `confidence_score`, then calls `write_graph_payload` (`dummyindex/context/export/graph.py:24-45`).

- A graph that fits in `max_file_bytes` (default 1,000,000) is one plain node-link JSON file (`dummyindex/context/export/storage.py:26,370-373`).
- A larger graph becomes a manifest plus content-addressed shards under `symbol-graph.parts/` (`dummyindex/context/export/storage.py:374-417`).
- Shard cuts follow record content. A record ends a shard with a chance that grows with its size, about one cut per 64 KiB (`dummyindex/context/export/storage.py:191-221`). One changed record then rewrites about one shard (`tests/context/export/test_shard_stability.py:46-56`). A small cap keeps greedy packing (`dummyindex/context/export/storage.py:202-203`).
- `_canonical_payload` sorts nodes by `id` and links by `(source, target, relation)`. It sorts hyperedges by their JSON bytes and stores them once (`dummyindex/context/export/storage.py:144-188`).
- After a manifest publish, shards that no manifest references and that are older than `SHARD_GRACE_SECONDS` (600) are deleted. Links, reparse points, and foreign names are never touched. A failed delete warns (`dummyindex/context/export/storage.py:291-344,415-417`). A reader on a superseded manifest then fails closed (`tests/context/export/test_graph_storage.py:315-327`).
- `read_graph_payload` reads either form. It checks each shard hash, size, and count, and the hash of the whole payload (`dummyindex/context/export/storage.py:424-518`). A missing shard names `dummyindex context rebuild --changed` as the fix.

**Derived artifacts.** `build_graph` hands the same graph to `write_graph_artifacts` (`dummyindex/context/build/graph.py:66`). It writes `features/seed-rank.json` and `features/graph-communities.json` (`dummyindex/context/build/communities.py:135-171`). A failure there warns and does not block the symbol graph (`dummyindex/context/build/graph.py:64-74`). Neither file touches the curated `features/graph.json`.

**Git detection.** `is_git_repo`, `resolve_git_dir`, and `submodule_paths` recognise plain, submodule, and worktree checkouts. They read the filesystem only. Malformed input reads as "not a repo" and never raises (`dummyindex/context/pipeline/io/git.py:19-74`).

## Contracts

Path guards (`dummyindex/context/pipeline/io/paths.py`):

- `resolve_under_root(candidate, root) -> Path | None` is pure. It returns the resolved path only when it is the root or lies under it. It catches `../` and absolute-path joins (`dummyindex/context/pipeline/io/paths.py:18-34`).
- `is_safe_read_target(path, *, max_bytes) -> bool` rejects symlinks, non-regular files, and files over `max_bytes`. It never raises (`dummyindex/context/pipeline/io/paths.py:37-53`).

Read seam (`dummyindex/context/pipeline/io/cache.py`):

- `read_source_bytes(path) -> bytes` is the one seam for source reads. Inside a cache block the first read is kept by `str(path)` (`dummyindex/context/pipeline/io/cache.py:94-110`).
- `build_read_cache()` is a context manager. Nested entries reuse the outer cache. It clears on exit and then prunes (`dummyindex/context/pipeline/io/cache.py:61-91`).
- `prune_cache(cache_dir, *, max_age_days, max_bytes, spare_after) -> int` returns the number of deleted files (`dummyindex/context/pipeline/io/cache.py:215-282`).

Extraction driver:

- `extract(paths, cache_root=None) -> dict` (`dummyindex/context/pipeline/extract/__init__.py:111-329`).
- `collect_files(target, *, follow_symlinks, root) -> list[Path]` (`dummyindex/context/pipeline/extract/__init__.py:332-390`).
- `_check_tree_sitter_version()` raises when tree-sitter is missing or older than Language API v2 (`dummyindex/context/pipeline/extract/__init__.py:53-68`).
- `_extract_generic(path, config) -> dict` is the parametric driver. It returns `nodes`, `edges`, and `raw_calls` (`dummyindex/context/pipeline/extract/generic.py:22-773`).
- `LanguageConfig` holds the knobs that each language wrapper passes (`dummyindex/context/pipeline/extract/config.py:15-48`).

Dispatch idioms (`dummyindex/context/pipeline/extract/python_dispatch.py`):

- `_resolve_python_dispatch(per_file, paths) -> list[dict]` returns `[]` when `tree_sitter_python` is missing (`dummyindex/context/pipeline/extract/python_dispatch.py:413-470`). It skips a file whose cached result uses another path shape (`dummyindex/context/pipeline/extract/python_dispatch.py:436`).
- `_collect_bindings` maps import-bound names to the real imported module stem. An aliased import resolves against its real module (`dummyindex/context/pipeline/extract/python_dispatch.py:102-187`).
- `_collect_shadowed` and `_walk_file` suppress a dict value whose name a function scope shadows (`dummyindex/context/pipeline/extract/python_dispatch.py:226-270,351-410`).

Clustering (`dummyindex/context/analysis/cluster.py`): `cluster` (80-125), `_partition` (67-73), `_louvain_partition` (32-45), `_leiden_partition` (48-64), `_split_community` (128-146).

Derived artifacts (`dummyindex/context/build/communities.py`):

- `compute_symbol_rank(g) -> dict[str, float]` is personalized PageRank by pure-Python power iteration (`dummyindex/context/build/communities.py:56-113`). It avoids `networkx.pagerank`, because NetworkX 3.x delegates that call to scipy. An optional numeric backend must never decide committed bytes.
- Entry points weigh 3.0, ordinary source 1.0, and test files 0.1 (`dummyindex/context/build/communities.py:177-221`).
- `build_seed_rank(scores, node_by_id, *, top_n=500) -> SeedRank` drops rationale nodes, rounds scores to 8 decimals, and sorts by `(-score, id)` (`dummyindex/context/build/communities.py:116-132`).
- `write_graph_artifacts(g, communities, features_dir, *, root=None) -> tuple[str, ...]` writes both files (`dummyindex/context/build/communities.py:135-171`).

Storage (`dummyindex/context/export/storage.py`): `write_graph_payload` (347-417), `read_graph_payload` (504-518), `shard_names` (243-267), `GraphStorageError` (40-41).

Textual references (`dummyindex/context/pipeline/build/references.py`): `_derive_textual_references` is a one-pass compiled-regex matcher (`dummyindex/context/pipeline/build/references.py:19-97`). `_text_for_scan` decodes `file_bytes` and falls back to a disk read (`dummyindex/context/pipeline/build/references.py:156-168`).

## Examples

Index a two-file Python project:

1. `collect_files(Path("proj"))` returns `[proj/auth.py, proj/models.py]`, sorted.
2. `extract([...])` checks the tree-sitter version and opens one read cache. Each file misses the cache on a first run. `extract_python` calls `_extract_generic`, and the result lands in `.context/cache/<sha256>.json`.
3. The dispatch pass and the import resolver run next. `from .models import Response` in `auth.py` gives `auth_digestauth --uses--> models_response` (INFERRED, 0.8).
4. `cluster(G)` partitions the graph. `to_json` writes `symbol-graph.json`. A graph over the cap becomes a manifest plus shards.
5. `build_graph` then writes `seed-rank.json` and `graph-communities.json`.

A rerun with no edits hits the cache for every file. It reproduces the same `symbol-graph.json`, and each file is read once.
