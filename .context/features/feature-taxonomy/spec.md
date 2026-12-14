# Feature taxonomy engine — spec

confidence: INFERRED

## Intent

The `context/domains/features/` domain is the curated **feature taxonomy** layer of `.context/`. It turns the deterministic call/community graph into per-feature folders (`.context/features/<id>/`).

It offers atomic, idempotent CRUD ops for the `/dummyindex` council and reconcile procedure: rename, merge, scaffold, assign, unassign, remove.

The ops never re-cluster. They never clobber LLM-enriched prose. Members are re-derived from `map/symbols.json`.

Each `feature.json` is the one record of a feature. `INDEX.json`, `INDEX.md`, `docs.md` and the seed scan are derived from it, never patched.

Every op validates fully before its first write. Writes go through `write_text_atomic` (`dummyindex/context/domains/features/helpers.py:167-172`). Every op writes under the `.context` write lock. An unreadable `feature.json` in any folder refuses the op before its first write (`ensure_records_readable`, `dummyindex/context/domains/features/indexes.py:125-139`). A rejected op leaves the tree byte-identical.

The domain also owns the **codebase scan** (`features/graph.json`, schema v2) and its self-contained three-tier viewer (`context/output/viewer/`). The viewer answers "how does this repo work, and how does it use AI?" for humans.

It also owns the tolerant loaders for the graph-consumption artifacts: `seed-rank.json` (`scan/rank.py`), `graph-communities.json` (`communities.py`), and `symbolRef` resolution (`scan/refs.py`).

## User-visible behavior

Ops run as `dummyindex context <cmd>` (CLI layer `dummyindex/context/cli/features.py`), on `<root>/.context/features/`.

The CLI maps domain `FeatureRenameError` to exit 2. A busy write lock (`TimeoutError`) prints one line and exits 1 (`_lock_busy`, `cli/features.py:35-38`). On success, each op prints a one-line summary.

- **features-rename** (`run_rename`, `cli/features.py:41-125`): moves `features/<from>/` to `features/<to>/`. Rewrites `feature_id`, `name`, and `summary` in `feature.json` and `feature_id` in every `flows/*.json`. Re-derives the indexes and `docs.md`. Edits the `graph.json` node in place. Idempotent when `from == to`. Setting `--name` or `--summary` flips confidence to `INFERRED`.
- **features-merge** (`run_merge`, `cli/features.py:128-180`): absorbs a trivial feature `--from` into `--into` as the `supporting` section. Appends the source `spec.md` prose into `<into>/supporting.md`, wrapped in sentinels. Re-merge appends, never clobbers. Unions `members`, `files`, and `entry_points` into the target. Deletes the source folder and drops it from `graph.json`. Logs a stage-0 architect entry. Rejects self-merge and unknown sections.
- **scaffold-feature** (`run_scaffold`, `cli/features.py:321-371`): creates `features/<id>/` for net-new `--file`s. Writes `feature.json` (members from symbols, `EXTRACTED`), a `spec.md` stub, a `.pending-enrichment` marker, and `docs.md` on catalog matches. Rejects an existing id, a reserved `community-*` id, no files, and a file missing or outside the repo.
- **assign-files** / **unassign-files** (`run_assign_files`/`run_unassign_files`, `cli/features.py:374-466`): add or remove `--file`s on an existing feature. Recompute members over the surviving file set. Re-derive the indexes and `docs.md`. Re-drop the pending marker. **Preserve** enriched `spec.md`, `plan.md`, and `concerns.md`. Unassign tolerates deleted paths and refuses to empty a feature.
- **features-remove** (`run_remove`, `cli/features.py:469-512`): deletes a dead feature's folder. The re-derived index then omits it. Refuses while the feature owns on-disk files or its `feature.json` is corrupt, unless `--force` is set.
- **mark-enriched** (`run_mark_enriched`, `cli/features.py:515-556`): clears the `.pending-enrichment` marker. A no-op when the marker is absent.
- **section-write** (`run_section_write`, `cli/features.py:260-318`): atomically places a markdown file into `features/<id>/<section>.md`. Sections `spec`, `plan`, and `concerns` are always writable. Legacy names are update-only. Other names need `--allow-new-section` (`_validate_section_name`, `cli/features.py:227-257`).
- **flow-remove** (`run_flow_remove`, `cli/features.py:183-224`): deletes a noise flow's `flows/<id>.{json,md}`. Prunes it from `feature.json`, the index, and `graph.json`.
- **features-list** (`run_features_list`, `cli/features.py:559-591`): `features-list --json` prints the machine listing for GUI callers. `list_features` (`features_list.py:32-87`) reads `INDEX.json` and accepts only integer `schema_version` 1. It drops an entry that breaks the minimum item shape and counts it in `skipped` (`_feature_item`, `features_list.py:90-123`). A failure prints `{"error": {"code", "message"}}` and exits 1. A usage error exits 2.
- **INDEX + scan artifacts**: `INDEX.json` is the agent-readable feature list. `INDEX.md` is the rendered table. `graph.json` is the **curated codebase scan**. `graph.html` is its viewer. It opens over `file://` with data inlined: no server, no network.

The viewer has **three tiers**:

- Tier 1 is the curated map.
- Tier 2 is a community overview: one supernode per `graph-communities.json` card. Cross-community call volume is the edge weight. The `Communities` button and `C` key open it.
- Tier 3 is focus and expand. Selecting a node whose `symbolRef` resolves reveals its top-k symbol-graph neighbors as read-only "ghost" annotations with `path:line` citations (`viewer/extras.py`).

All tiers ship in one file, through a second `graph-extras` data island. When the extras artifacts are absent, each tier degrades alone. The viewer then shows the plain curated map.

- **scan-check** (`run`, `cli/scan.py:18-112`): validates `graph.json` against the schema-v2 contract. It reports **every** violation in one pass, each with a JSON path.
  - It resolves each node's `symbolRef` against the extraction artifacts on disk (`load_symbol_ref_index`, `scan/refs.py:81`).
  - An unresolvable ref is a `symbol_ref_unresolved` error.
  - Refs with **no** artifact to check against collapse into one warning, `symbol_ref_unchecked`.
  - Exit `0` means clean. Warnings print but are never fatal. Exit `1` means error-severity violations. Exit `2` means nothing to check.

### The scan is seeded, then curated

`graph.json` follows the two-stage contract of `spec.md`.

- **Seed** (`seed_scan`, `scan/seed.py:84-135`): written at ingest, `confidence: EXTRACTED`. One `service` node per feature and one `entry` per flow. Cross-feature `calls` edges collapse from the symbol graph `calls` and `uses` links, ranked by call volume.
  - When `features/seed-rank.json` exists, the seed consumes it: personalized PageRank over the symbol graph, written by `context/build/communities.py`.
  - `load_seed_rank` (`scan/rank.py:52-82`) reads it. Features are ordered by summed member rank (`_feature_sort_key`, `seed.py:138-152`). Entry flows sort by their entry point's rank (`_entry_sort_key`, `seed.py:211-214`).
  - Every node carries `evidence: EXTRACTED`. Where a member resolves, it also carries a `symbolRef` (`_top_member_ref`, `seed.py:155-166`).
  - Without the artifact, the seed falls back to file-count ordering, with no `evidence` or `symbolRef` fields.
  - Output is deterministic. `project.date` stays unset, so a rebuild creates no git noise.
  - The seed knows code shape, not meaning. It cannot see the AI surface.
- **Curated**: the `council/58-codebase-scan.md` stage rewrites it against real source and flips `confidence` to `INFERRED`.
- **Preserved**: `rebuild_features_graph` regenerates an `EXTRACTED` scan. It leaves an `INFERRED` scan verbatim (`_curated_scan`, `indexes.py:453-471`).
  - The check keys on confidence **alone, not validity**. A curated map cannot be re-derived.
  - A cap violation means run `scan-check`. It never means delete the map.

Caps are the feature. Limits are ≤ 120 nodes and 240 edges (`MAX_SCAN_NODES`/`MAX_SCAN_EDGES`, `constants.py:19-20`). The ranked seed aims at 40-80 nodes. The cap leaves the council room to promote the AI surface.

Node kinds: `entry cron agent model tool service store external`. Edge kinds: `calls reads writes triggers`. Node `symbolRef` text is capped at 120 (`MAX_NODE_SYMBOL_REF`, `constants.py:34`).

## Contracts

Public surface re-exported from `dummyindex/context/domains/features/__init__.py:35-59`.

- `scaffold_features(context_dir, graph_data, *, root=None, flow_depth=_DEFAULT_FLOW_DEPTH, doc_catalog=None) -> ScaffoldResult`: `builder.py:39-179`. Build-time scaffolder: Leiden communities become features, and in-degree-0 call nodes become BFS flows.
  - Drops parser-artifact `__init__.py`-only communities (`_is_parser_artifact`, `builder.py:183-196`).
  - Reads the on-disk ranked shortlist (`load_seed_rank`, `builder.py:162`), so scaffold and rebuild cannot drift.
- `rename_feature(features_dir, *, from_id, to_id, new_name=None, new_summary=None) -> RenameResult`: `ops.py:111-194`.
- `merge_feature(features_dir, *, from_id, into_id, as_section, note=None) -> MergeResult`: `ops.py:200-241`. `_merge_locked` (`ops.py:244-319`) does the merge under the write lock. `merge_feature` then appends the council log entry, because `append_log` takes the same non-re-entrant lock.
- `remove_flow(features_dir, *, feature_id, flow_id) -> RenameResult`: `ops.py:323-376`.
- `write_section(features_dir, *, feature_id, section, source_file) -> Path`: `ops.py:379-413`. The domain rejects an empty name, `/`, `\`, and a leading `.`. The CLI does the section gating.
- `scaffold_feature(features_dir, *, repo_root, feature_id, name, files, summary=None) -> PlacementResult`: `placement.py:39-114`.
- `assign_files(features_dir, *, repo_root, feature_id, files) -> PlacementResult`: `placement.py:117-171`.
- `unassign_files(features_dir, *, repo_root, feature_id, files) -> PlacementResult`: `placement.py:174-233`.
- `remove_feature(features_dir, *, feature_id, repo_root, force=False) -> RemoveResult`: `placement.py:236-284`.
- `clear_pending_enrichment(features_dir, feature_id) -> Optional[str]`: `placement.py:313-332`.
- `rebuild_index(context_dir, *, write=True) -> IndexRebuild`: `indexes.py:109-122`. Derives `INDEX.json` from the `feature.json` files, sorted by id.
  - A spliced, duplicated or stale index heals. Extra top-level keys carry over. It writes only on change. `write=False` is a dry run.
  - A rebuild with `write=True` raises `FeatureRenameError` over an unreadable record (`_rebuild_index`, `indexes.py:150-189`). The index then never drops it. A dry run skips the record with a stderr warning (`_read_records`, `indexes.py:57-92`). The folder name wins over a mismatched `feature_id`.
  - Legacy migration: a record without `name`, `summary` or `confidence` takes them from the old index entry (`_backfill_legacy_metadata`, `indexes.py:222-289`). It never overwrites a key.
  - `IndexRebuild.problems` lists duplicate or absent ids and folder mismatches (`_index_problems`, `indexes.py:192-215`). `context check` fails on them.
- `refresh_features_index_md(features_dir) -> Path`: `indexes.py:326-340`. Re-derives `INDEX.json` first, then renders `INDEX.md`. It creates a missing `INDEX.json`. It raises `FileNotFoundError` when no `INDEX.json` and no `feature.json` exist. It raises `FeatureRenameError` over an unreadable record.
- `rebuild_features_graph(features_dir) -> tuple[Path, Path]`: `indexes.py:343-431`. It loads the same on-disk `seed-rank.json` the scaffolder consumed (`indexes.py:423`), so both paths stay byte-identical.
- `regenerate_feature_docs(context_dir, *, only=None, write=True) -> DocsRegen`: `docs.py:50-84`. `docs.md` is a pure function of `feature.json`, the source-docs catalog and `map/symbols.json`. It deletes the `docs.md` of a feature with no match. Rename, merge and every placement op call it.
  - A doc matches on a feature path, a backticked member symbol, or the feature name in its title (`_doc_matches_feature`, `docs.py:224-262`).
  - A symbol name that several features use links nothing. Dunders and file names are generic (`_is_generic_symbol`, `docs.py:217-221`).
  - A repo path finds the doc first. The catalog `abs_path` is a fallback (`_doc_file`, `docs.py:168-172`).
- `_graph_view(...) -> dict`: `render.py:166-188`. Thin wrapper over `seed_scan(features, flows, *, project_name, slug, links=(), rank=None, max_nodes, max_edges) -> Scan`: `scan/seed.py:84-135`. `slugify`: `scan/seed.py:36-39`.
- `load_seed_rank(features_dir) -> SeedRank | None`: `scan/rank.py:52-82`. Frozen `SeedRank` and `RankEntry` (`rank.py:36,25`). Missing, unreadable, or malformed input loads as `None`, never a failed seed. Malformed rows are skipped.
- `load_symbol_ref_index(features_dir) -> SymbolRefIndex | None`: `scan/refs.py:81-103`. Frozen `SymbolRefIndex(ids, sources)` with `.resolves(ref)` (`refs.py:71-78`).
  - Walks the `REF_ARTIFACTS` registry (`refs.py:64-67`): `symbol-graph.json` node ids and `graph-communities.json` slugs. A new artifact takes one registry entry.
  - Returns `None` when no registered artifact is readable. The caller then degrades the check to a warning.
- `rollup_communities(node_by_id, communities, scores, *, owner_of_symbol=None, rationale_of=None, root=None, top_k=COMMUNITY_TOP_K) -> GraphCommunities`: `communities.py:88-137`.
  - Pure roll-up of `analysis.cluster`'s partition into `features/graph-communities.json` cards. Frozen types: `GraphCommunities`, `GraphCommunity`, `CommunityMember` (`communities.py:76,56,40`).
  - Each card has a **stable slug**: `<dominant-feature>-<top-member>` (`_community_slug`, `:150-160`). The slug never uses the raw partition int, which renumbers between runs.
  - Colliding slugs get deterministic ordinals (`_dedupe_slugs`, `:196-223`).
- `validate_scan(payload, *, symbol_refs=None) -> tuple[ScanViolation, ...]`: `scan/validate.py:84-129`. `ScanViolation(code, path, message, severity=ERROR)`: `scan/validate.py:68-81`.
  - Pure: returns violations, raises nothing.
  - `severity` is `ScanViolationSeverity` (`dummyindex/context/enums.py:86`). `ERROR` breaks the exit code. `WARNING` marks a check that could not run.
- `rename_node` / `drop_nodes` / `drop_feature`: `scan/mutate.py:40,83,101`. Each returns a **new** payload, or `None` when nothing matched, so `ops._rewrite_scan` (`ops.py:81-107`) can skip the write.
- Frozen scan models `Scan`/`ScanNode`/`ScanEdge`/`ScanChip`/`ScanProject`/`ScanStats`: `scan/models.py`. Optional fields are omitted from the wire shape, not emitted as `null`.
  - `ScanNode` has two optional graph-consumption fields (`scan/models.py:68-69`). `symbol_ref` (wire `symbolRef`) pins the box to a `symbol-graph.json` node id or a community slug.
  - `evidence` is a `ScanEvidence` value (`dummyindex/context/enums.py:71`). `EXTRACTED` means the node survived the seed verbatim. `INFERRED` means the authoring stage added or reshaped it.
  - `evidence` is not `ConfidenceLevel` (`pipeline/enums.py:13`). That enum grades whole artifacts and has a third member the wire format forbids.
- `render_viewer_html(scan, *, features_dir=None) -> str`: `context/output/viewer/__init__.py:79-95`. Template `VIEWER_HTML` lives in the same module (`:26-76`), split across `viewer/styles.py`, `viewer/script.py`, and `viewer/tiers.py`.
  - With `features_dir`, the tier-2 and tier-3 extras come from the on-disk artifacts and inline as a second data island. Without it, the empty placeholder stays.
- `build_viewer_extras(scan, cards_payload, graph_payload, rank_payload, *, root=None, top_k=8, budget_bytes=300*1024) -> ViewerExtras`: `viewer/extras.py:139-170` (pure). `load_viewer_extras(scan, features_dir) -> ViewerExtras`: `extras.py:173-185` (file I/O).
  - Tier 3's index maps each resolving `symbolRef` to its top-`EXPANSION_TOP_K` (8) neighbors, ranked by seed PageRank.
  - The index is hard-capped at `EXPANSION_BUDGET_BYTES` (300 KiB, `extras.py:24-25`). Truncation drops whole entries by rank. The full symbol graph is **never** inlined.
- `_project_name(context_dir, root=None)`: `helpers.py:138-148`. The rebuild path reads the root ingest in `meta.json` (`_indexed_root`, `helpers.py:151-164`). Otherwise, `--root` elsewhere lets a refresh rename the project.
- Frozen dataclasses `Feature`/`Flow`/`FlowStep` + result types `ScaffoldResult`/`RenameResult`/`MergeResult`/`RemoveResult`/`PlacementResult`: `models.py:19-136`. Exception `FeatureRenameError(ValueError)`: `errors.py:6-8`.

## Examples

Scaffold a new feature for two net-new files (the reconcile placement path):

```
dummyindex context scaffold-feature --id payments-webhook \
  --name "Payments webhook" \
  --file src/pay/webhook.py --file src/pay/verify.py
# → context scaffold-feature: created payments-webhook (2 file(s), 7 member(s))
```
