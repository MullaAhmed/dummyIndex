## Data integrity

- **Seed-rank bytes rest on graph insertion order.** `_pagerank` walks `list(g)` in insertion order, and the float sums set the emitted bytes (`dummyindex/context/build/communities.py:76-113`). The graph comes from sorted node-link data today, so the order is stable. A different graph build, or a NetworkX change, would churn committed bytes with no edit here. The 8-decimal rounding hides float noise and not order changes (`dummyindex/context/build/communities.py:44,159`). It is not a live bug.

- **The dispatch pass can skip a file on a cached rerun.** It skips a file whose cached result uses another path shape (`dummyindex/context/pipeline/extract/python_dispatch.py:436`). A cache entry from another working directory, or a relative-versus-absolute path, then loses its dispatch edges. A cold run keeps them. The determinism test covers only the same path shape (`tests/context/pipeline/extract/test_python_dispatch.py:331`).

- **`collect_files` and `extract` share one extension table.** `_EXTENSIONS` is `set(_DISPATCH)` (`dummyindex/context/pipeline/extract/__init__.py:337`), so every dispatched language is collected (`dummyindex/context/pipeline/extract/__init__.py:71-105`). A test covers eight languages that the old list missed (`tests/context/pipeline/extract/test_extract_hardening.py:210-226`). No concern.

- **The read cache and prune state are module globals.** `_BUILD_READ_CACHE`, `_BUILD_CACHE_DIRS`, and `_BUILD_STARTED_AT` are shared by every thread in a process (`dummyindex/context/pipeline/io/cache.py:47-49,61`). Two builds in one process would share one byte-state and one prune start time. The module comment and the `build_read_cache` docstring now state this limit (`dummyindex/context/pipeline/io/cache.py:44-45,69-70`). The CLI runs one build per process, so the risk is low.

- **A hit refreshes age on a best-effort basis.** `os.utime` failures are swallowed (`dummyindex/context/pipeline/io/cache.py:392-393`). On a read-only checkout a used entry keeps its old mtime. The 30-day prune can then delete it, which costs one re-extraction (`dummyindex/context/pipeline/io/cache.py:215-282`). The risk is low.

- **Pruning keeps a concurrent writer's generation.** `_prune_shards` re-reads the live manifest and keeps its shards, so a concurrent writer's generation survives (`dummyindex/context/export/storage.py:302-303`). New shards are touched before the publish (`dummyindex/context/export/storage.py:270-278,410`). A publish slower than the grace period is the one gap. No concern at 600 seconds.

- **Cache key and frontmatter rule are deliberate.** A frontmatter-only edit to a `.md` file is a cache hit, because the hash covers the body only (`dummyindex/context/pipeline/io/cache.py:124-154`). A caller who expects a re-index sees no change. No concern, but it surprises users.

## Security

- **Cache entries are trusted when well formed.** `_is_valid_cache_payload` checks shape only (`dummyindex/context/pipeline/io/cache.py:348-365`). A well-formed hostile entry still joins the graph. The real containment is the cache-dir confinement (`dummyindex/context/pipeline/io/cache.py:157-174`). A writer who can create `.context/cache/<hash>.json` in the repo can plant graph content. The team accepts this risk.

- **Symlink containment is walk-time only.** `collect_files` drops an escaping leaf at emission (`dummyindex/context/pipeline/extract/__init__.py:382-387`). A symlink swapped after the walk is read anyway, because `read_source_bytes` reads with `Path.read_bytes` and runs no check (`dummyindex/context/pipeline/io/cache.py:102-110`). `is_safe_read_target` is the primitive for a read-time guard. Only `domains/reality_check/verify.py` calls it. The risk is low and needs a hostile repo.

- **`git.py` returns attacker-shaped paths.** `resolve_git_dir` and `submodule_paths` return resolved paths from `gitdir:`, `commondir`, and `.gitmodules` content (`dummyindex/context/pipeline/io/git.py:33-74`). Such content can point anywhere on disk. Each caller must contain the result. The module runs no subprocess, so no command injection exists (`dummyindex/context/pipeline/io/git.py:1-8`).

- **The reference matcher resists ReDoS.** Every needle goes through `re.escape`. The alternation sits inside one zero-width lookahead with no outer quantifier (`dummyindex/context/pipeline/build/references.py:112-116`). A text of up to 2 MiB is scanned and larger files are skipped (`dummyindex/context/pipeline/build/references.py:153,156-168`). Keep both properties. No concern.

- **Graph storage refuses linked paths.** `_plain_path` rejects links, reparse points, drive paths, and `..` parts (`dummyindex/context/export/storage.py:72-106`). Reads use `O_NOFOLLOW` and a byte cap (`dummyindex/context/export/storage.py:109-131`). Pruning never deletes links, non-files, or foreign names (`dummyindex/context/export/storage.py:309-318`). The tests cover each case (`tests/context/export/test_graph_storage.py:372-406,489-530`). No concern.

- **Cache pruning only touches plain entries.** Only direct children named `<sha256>.json`, or orphan temp names, that are regular unlinked files qualify (`dummyindex/context/pipeline/io/cache.py:241-254`). The version stamp and foreign files stay. No concern.

## Product surface

- **Skipped files appear in coverage, not in the run output.** `extract` records `unsupported` and `pending` states (`dummyindex/context/pipeline/extract/__init__.py:158-181`). The extractor prints only progress lines (`dummyindex/context/pipeline/extract/__init__.py:149-153,183-184`). `coverage.json` reads the states (`dummyindex/context/build/coverage.py:50-60`). A user who runs `extract` alone sees no "0 of N files were extractable" notice. An empty or wrong path gives a silent empty graph.

- **Small repos get no heartbeat.** Progress prints only for 100 files or more (`dummyindex/context/pipeline/extract/__init__.py:108,149,183`).

- **Huge repos have no scaling path.** Extraction is one serial loop with no batching or memory cap (`dummyindex/context/pipeline/extract/__init__.py:148-183`). The full node and edge lists stay in memory while the writer builds one payload (`dummyindex/context/export/storage.py:368-373`). Sharding bounds the file size and not the memory use.

- **Cache limits have no setting.** The 30-day and 64 MiB limits are constants (`dummyindex/context/pipeline/io/cache.py:41-42`). A repo that needs a larger cache cannot change them. A build larger than the cap keeps what it used, so the cap is soft.

- **Test-file down-weighting is a name heuristic with no knob.** `_is_test_path` matches test directories and test-like stems (`dummyindex/context/build/communities.py:209-221`). Test files weigh 0.1 and entry points weigh 3.0 (`dummyindex/context/build/communities.py:36-38`). A repo whose code lives under `testing/` gets its rank suppressed about tenfold. `seed-rank.json` does not record which nodes were down-weighted.

- **The dispatch pass degrades in silence.** It returns `[]` when `tree_sitter_python` is missing, and it skips unparseable files (`dummyindex/context/pipeline/extract/python_dispatch.py:413-470`). The caller logs a warning only for an outright exception (`dummyindex/context/pipeline/extract/__init__.py:195-216`). The graph then lacks dispatch edges with no signal.

- **A missing tree-sitter fails loud.** `_check_tree_sitter_version` names the exact `pip` command before any work starts (`dummyindex/context/pipeline/extract/__init__.py:53-68`). No concern.

## Maintainability

- **A stale comment follows `to_json`.** `build_graph` says the exporter ends without a final newline and calls `normalize_eof_newline` (`dummyindex/context/build/graph.py:60-62`). `_json_bytes` already ends every file with a newline (`dummyindex/context/export/storage.py:52-65`). The call does nothing for this file. Fix: correct the comment or drop the call.

- **The wiring hosts live in another feature.** `index-lifecycle` owns `dummyindex/context/build/graph.py`, `dummyindex/context/build/runner.py`, `dummyindex/context/build/incremental.py`, and `dummyindex/context/build/enriched_refresh.py`. A change there does not mark this feature as drifted. The graph contract spans both features.
