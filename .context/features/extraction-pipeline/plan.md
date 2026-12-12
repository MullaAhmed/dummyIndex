# extraction-pipeline — plan

`confidence: INFERRED`

## Where it lives

- `dummyindex/context/pipeline/extract/` is the tree-sitter front end. `__init__.py` is the public surface (`extract`, `collect_files`).
- `generic.py` holds `_extract_generic`, the parametric driver. `config.py` defines `LanguageConfig`.
- `common.py` has `_make_id`, `_read_text`, and `_find_body`. `imports.py` and `helpers.py` hold import handlers and extra-walk helpers. `language_configs.py` builds one `LanguageConfig` per language.
- `languages/` wraps each `extract_<lang>`. Most wrappers are thin `_extract_generic` calls in `wrappers.py`. Blade, Dart, Elixir, Go, Julia, PowerShell, Rust, Verilog, and Zig have custom walks.
- `python_rationale.py` is the docstring and rationale post-pass. `resolve.py` holds the Python and Java import resolvers. `python_dispatch.py` is the narrow dispatch-idiom post-pass.
- `dummyindex/context/pipeline/io/` holds `cache.py` (read seam, content-hash cache, pruning), `git.py` (pure-filesystem repo detection), and `paths.py` (path guards).
- `dummyindex/context/analysis/cluster.py` does community detection. The committed path is NetworkX-Louvain. Leiden is off the path.
- `dummyindex/context/export/` holds `graph.py` (`to_json`), `common.py` (small helpers), and `storage.py` (plain or sharded JSON storage).
- `dummyindex/context/build/communities.py` derives `features/seed-rank.json` and `features/graph-communities.json`. This feature owns that module only.
- The `index-lifecycle` feature owns the wiring hosts: `dummyindex/context/build/graph.py`, `dummyindex/context/build/runner.py`, `dummyindex/context/build/incremental.py`, `dummyindex/context/build/enriched_refresh.py`, `dummyindex/context/pipeline/build/references.py`, and `dummyindex/context/pipeline/build/structure.py`. The `source-docs` feature owns `dummyindex/context/pipeline/io/detect.py`.
- Tests sit under `tests/context/pipeline/extract`, `tests/context/pipeline/io`, `tests/context/pipeline/build`, `tests/context/analysis`, `tests/context/export`, and `tests/context/build/test_communities.py`. `tests/context/pipeline/test_cache_prune.py` covers pruning, including an entry stamped one clock tick before the build start (`tests/context/pipeline/test_cache_prune.py:168-180`), and `tests/context/export/test_shard_stability.py` covers shard cuts.

## Architecture

- `extract()` runs per-file extraction and then cross-file synthesis inside one `build_read_cache()` block (`dummyindex/context/pipeline/extract/__init__.py:147-281`).
- The per-file pass maps each extension to an extractor and caches the result by content hash.
- The cross-file pass runs the dispatch post-pass, the `id_remap` step, the Python and Java import resolvers, and the global-label call resolution, in that order (`dummyindex/context/pipeline/extract/__init__.py:193-318`).
- `cluster()` runs seeded NetworkX-Louvain on the committed path, and re-indexes by `(-size, smallest member)` (`dummyindex/context/analysis/cluster.py:80-125`).
- `to_json()` hands the graph to `write_graph_payload`. That writer sorts every record and publishes plain JSON or a manifest with shards (`dummyindex/context/export/storage.py:347-417`).
- `dummyindex/context/build/communities.py` reads the same in-memory graph in `build_graph` and writes the two derived files (`dummyindex/context/build/graph.py:64-74`).
- The chain has no LLM and is deterministic, so the artifacts are byte-identical run to run.

## Data model

- **Node** (`dict`): `{id, label, file_type, source_file, source_location}`. `source_location` is `"L<line>"` (`dummyindex/context/pipeline/extract/generic.py:60-71`). The ID comes from `_make_id` (`dummyindex/context/pipeline/extract/common.py:15-19`).
- **Edge** (`dict`): `{source, target, relation, confidence, source_file, source_location, weight}` (`dummyindex/context/pipeline/extract/generic.py:73-91`). Later passes add `confidence_score`. `confidence` is a `ConfidenceLevel` value: `EXTRACTED`, `INFERRED`, or `AMBIGUOUS`.
- **`extract()` return**: `nodes`, `edges`, `file_status`, `file_bytes`, and two zero token counts (`dummyindex/context/pipeline/extract/__init__.py:322-329`). The per-file result also carries `raw_calls` for the global-label loop (`dummyindex/context/pipeline/extract/generic.py:432,773`).
- **`file_status`** maps `str(path)` to `{state, reason}`. The state is `parsed`, `unsupported`, or `pending` (`dummyindex/context/pipeline/extract/__init__.py:158-181`).
- **Communities**: `dict[int, list[str]]`. Key 0 is the largest. Each value is a sorted node-ID list (`dummyindex/context/analysis/cluster.py:125`).
- **Cache entry**: `.context/cache/<sha256>.json`, one per file content (`dummyindex/context/pipeline/io/cache.py:392-411`).
- **`symbol-graph.json`** is node-link JSON. Nodes gain `community` and `norm_label`, and links gain `confidence_score` (`dummyindex/context/export/graph.py:30-42`). Past the byte cap, the file is a manifest with `format`, `version`, `max_file_bytes`, `graph_sha256`, `counts`, `metadata`, and `shards` (`dummyindex/context/export/storage.py:392-400`). Each shard is `{kind, records}` under `symbol-graph.parts/<sha256>.json` (`dummyindex/context/export/storage.py:197-221,381`).
- **`seed-rank.json`** is `SeedRank.to_dict()`, the top 500 `RankEntry{id, score}` rows (`dummyindex/context/build/communities.py:116-132`). The scan seed consumes it.
- **`graph-communities.json`** has one card per Louvain community, built by `rollup_communities` (`dummyindex/context/build/communities.py:135-171`). The owning feature comes from the on-disk taxonomy and is absent on a fresh ingest.

## Key decisions

- **Determinism is enforced at named seams.** Both partition paths take `_RANDOM_SEED` (`dummyindex/context/analysis/cluster.py:19,41,61`). Size ties break on the smallest member (`dummyindex/context/analysis/cluster.py:124`). The storage writer sorts all records (`dummyindex/context/export/storage.py:144-188`). `collect_files` returns sorted paths (`dummyindex/context/pipeline/extract/__init__.py:382,415`).
- **One parametric driver over many extractors.** `_extract_generic` absorbs the common tree walk and call-graph logic. The module keeps it whole on purpose, because a split would thread too much state (`dummyindex/context/pipeline/extract/generic.py:1-7`).
- **The cache key is content, not path.** `file_hash` ignores its `root` argument (`dummyindex/context/pipeline/io/cache.py:135-149`). A move or a different working directory hits the same entry.
- **The cache cleans itself.** A build prunes stale and oversize entries at its end and spares what it used. The spare time adds a 2 s slack for coarse file clocks (`dummyindex/context/pipeline/io/cache.py:47-50`). Pruning is best effort, so it never fails a build (`dummyindex/context/pipeline/io/cache.py:210-277`).
- **Errors stay local.** A parse error gives a `pending` entry. A resolver error gives a logged warning (`dummyindex/context/pipeline/extract/__init__.py:173-181,195-216`).
- **Committed bytes never depend on an optional backend.** Communities use Louvain only. Rank uses pure-Python power iteration. The reason is that a backend whose presence varies per machine would change the bytes.
- **Dispatch resolution favors precision and fails soft.** An edge appears only when the value matches a known symbol. A key claimed by several sources is skipped (`dummyindex/context/pipeline/extract/python_dispatch.py:62-86`).
- **Shard cuts follow content.** A changed record rewrites about one shard, so git history grows slowly (`dummyindex/context/export/storage.py:191-221`). Pruning waits `SHARD_GRACE_SECONDS`, so a reader on an older manifest can finish. After the grace it fails closed (`dummyindex/context/export/storage.py:27,291-344`).
- **Storage refuses linked paths.** Every storage path goes through `_plain_path`, and reads use `O_NOFOLLOW` (`dummyindex/context/export/storage.py:72-131`).
- **Textual references use one regex pass.** `_build_matcher` joins escaped needles into one lookahead alternation (`dummyindex/context/pipeline/build/references.py:100-116`). Each file is scanned once.

## Open questions

- The cache limits are fixed constants: 30 days and 64 MiB (`dummyindex/context/pipeline/io/cache.py:41-42`). Decide whether a user needs a setting.
- `_write_bytes_atomic` repeats `shared/atomic_io.replace_bytes` and says so (`dummyindex/context/pipeline/io/cache.py:172-178`). Merge them when the retry rules agree.
- `is_safe_read_target` is not on the extractor read path. Only `domains/reality_check/verify.py` uses it. A read-time guard would belong in `generic.py` (`dummyindex/context/pipeline/io/paths.py:37-53`).
