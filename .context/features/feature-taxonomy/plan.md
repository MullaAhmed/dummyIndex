# Feature taxonomy engine — plan

confidence: INFERRED

## Where it lives

`dummyindex/context/domains/features/` is one self-contained domain. One module per concern:

- `builder.py`: build-time `scaffold_features` (graph to folders, one-shot clustering), `_write_all` (`builder.py:236-326`), and the parser-artifact filter (`builder.py:183-196`). Loads the on-disk `seed-rank.json` for the scan seed (`builder.py:162`).
- `ops.py`: taxonomy CRUD on *existing* folders: `rename_feature` (`ops.py:94`), `merge_feature` (`ops.py:184`), `remove_flow` (`ops.py:291`), `write_section` (`ops.py:345`). The `_locked` decorator takes the write lock for each op (`ops.py:38-46`).
- `placement.py`: the reconcile and placement family: `scaffold_feature` (`:38`), `assign_files` (`:115`), `unassign_files` (`:170`), `remove_feature` (`:230`), `clear_pending_enrichment` (`:306`).
- `indexes.py`: `rebuild_index` (`:100`), `refresh_features_index_md` (`:289`), `rebuild_features_graph` (`:306`), `_load_symbols_map` (`:437`).
- `docs.py`: per-feature `docs.md` from the source-docs catalog (`regenerate_feature_docs`, `docs.py:50`). `render.py`: markdown stubs and `_graph_view` (`render.py:166`). `models.py`: frozen dataclasses.
- `communities.py`: the community mid-tier. Frozen `GraphCommunities`, `GraphCommunity`, and `CommunityMember` models. The pure `rollup_communities` roll-up with stable slugs (`communities.py:88,150`).
- `constants.py`, `errors.py`, `helpers.py` (atomic writers, slug and path coercion), `__init__.py` (re-exports).
- `domains/features_list.py`: the read-only `features-list --json` listing over `INDEX.json` (`list_features`, `features_list.py:33`). It reuses `_validate_feature_id` (`features_list.py:127-132`).

CLI bindings: `dummyindex/context/cli/features.py` and `dummyindex/context/cli/scan.py`.

Codebase scan: `dummyindex/context/domains/features/scan/{models,seed,validate,mutate,rank,refs}.py`. `rank.py` loads the `seed-rank.json` shortlist. `refs.py` builds the `symbolRef` index.

Viewer: `dummyindex/context/output/viewer/{__init__,styles,script,tiers,extras}.py`. `tiers.py` is the tier-2/3 JS. `extras.py` precomputes the second data island.

Tests: `tests/context/domains/features/`, `tests/context/domains/test_features_list.py`, `tests/context/cli/test_{features_list,features_lock,scan_check}*.py`, `tests/context/output/test_viewer_extras.py`.

## Bounded context

This domain owns **the shape of the feature taxonomy on disk**. That means which folders exist under `.context/features/`, what each `feature.json` claims, and the derived INDEX and graph that mirror it.

It does **not** own clustering (see Dependencies).

It does **not** own enriched prose. The council and reconcile procedure author `spec.md`, `plan.md`, and `concerns.md`. This domain only *places* and *preserves* them.

The same split holds for the graph-consumption artifacts. The PageRank computation and the `seed-rank.json` and `graph-communities.json` writes live upstream in `context/build/communities.py`. This domain owns their **models, roll-up logic, and tolerant loaders** (`communities.py`, `scan/rank.py`, `scan/refs.py`).

Every mutation here is a structural edit, never a re-derivation of curated content.

## Architecture

- A build-time `scaffold_features` pass clusters the call/community graph into per-feature folders **once**.
- Afterwards, atomic CRUD ops reshape that taxonomy in place. All but `write_section` and `clear_pending_enrichment` hold `context_write_lock` for their writes.
- The ops derive `members` from `map/symbols.json` and never re-cluster. They preserve LLM-enriched markdown.
- `feature.json` is the one source of truth. After a mutation, `INDEX.json`, `INDEX.md`, `docs.md` and the seed scan regenerate from the feature folders.
- `graph.json` regenerates only while it is still the deterministic seed. A curated (`INFERRED`) scan is kept verbatim.
- So mutating ops edit the scan in place through `scan/mutate.py`. Otherwise a removed feature would linger on the map forever.

## Two op families (the load-bearing split)

- **`ops.py`: edits existing folders.** `rename`, `merge`, `remove_flow`, and `write_section` assume the feature already exists. They move, rewrite, or append. `merge` is the only op that touches curated prose. It does so only by *appending* under sentinels.
- **`placement.py`: reconciles files and taxonomy.** `scaffold`, `assign`, `unassign`, and `remove` are driven by the set of repo files a feature owns. Members are recomputed from that file set on every call (`_members_for_files`, `placement.py:400-415`).

Both families share `helpers.py` (atomic writers, slug validation). They raise the same `FeatureRenameError`. The split is *which authority drives the mutation*: a named id (`ops`) or a file set (`placement`).

## Data model

- **`feature.json`** (`Feature.to_dict`, `dummyindex/context/domains/features/models.py:73`):
  - Fields: `schema_version`, `feature_id`, `kind`, `name`, `summary`, `members` (symbol ids), `files`, `entry_points`, `flow_ids`, `confidence`.
  - `kind` is `"community"`, with `"entry_point_group"` reserved.
  - `files` are repo-relative POSIX, sorted and unique.
  - `confidence` is `EXTRACTED` (deterministic) or `INFERRED` (enriched).
- **`flows/<id>.json`** (`Flow.to_dict`, `dummyindex/context/domains/features/models.py:47`): `flow_id`, `feature_id`, `entry_point` plus label and path, ordered `steps` (`FlowStep`: depth/node_id/label/path/range), `files`.
- **`basis.json`**: written by the per-feature reconcile stamp, not by this domain. It lives in the feature folder, so rename moves it and remove deletes it. Merge does not copy it.
- **`INDEX.json`**: `{schema_version, features: [{feature_id, kind, name, summary, member_count, file_count, entry_point_count, flow_count, confidence, path}], flow_count}`. It is a derived copy. `rebuild_index` writes it (`indexes.py:100-152`), one row per readable `feature.json` (`_index_entry`, `indexes.py:255-268`). `builder._write_all` writes the first copy.
- **`graph.json`**: the curated codebase scan (schema v2), seeded by `_graph_view`, then `seed_scan` (`render.py:166`, `scan/seed.py:84`). Nodes: `entry`, `cron`, `agent`, `model`, `tool`, `service`, `store`, `external`. Edges: `calls`, `reads`, `writes`, `triggers`. Capped at 120 nodes and 240 edges (`constants.py:19-20`).
  - The seed emits one `service` per feature and one `entry` per flow.
  - It collapses cross-feature `calls` from the symbol graph links, ranked by volume (`_load_call_links`, `indexes.py:397-413`). Flows alone are not enough, because council stage 4 discards most of them.
  - With a `seed-rank.json`, selection and ordering are rank-driven. Without it, the seed uses file-count ordering, byte-identical to the pre-rank shape.
- **`seed-rank.json`** (`SeedRank.to_dict`, `scan/rank.py:36`): schema v1, `{schema_version, ranked: [{id, score}]}`. It is the personalized-PageRank shortlist over `symbol-graph.json`, highest score first.
  - Entry order is part of the contract (committed and diffed).
  - Upstream `context/build/communities.py` *writes* it. This domain only *loads* it (`load_seed_rank`, `rank.py:52`), tolerantly.
- **`graph-communities.json`** (`GraphCommunities.to_dict`, `communities.py:76`): schema v1, one card per symbol-graph community. Card shape: `{slug, size, feature?, summary?, members: [{id, label, score, path?}]}`.
  - Cards sort by slug. Members sort by rank. Top-10 per card (`COMMUNITY_TOP_K`, `communities.py:28`).
  - The slug is `<dominant-feature>-<top-member>` (`_community_slug`, `:150`), never the partition int. Partition ids renumber between runs, and a renumbered identity would break every `symbolRef` pinned to it.
  - Rationale nodes are neither members nor size.
  - `context/build/communities.py` writes it, via this domain's `rollup_communities`.
- **Member derivation** (`_members_for_files`, `placement.py:400-415`): load `<context>/map/symbols.json` (parent of `features/`, plus `map/`). Select symbol ids whose `path` is in the feature's file set, sorted. An absent map gives empty members.
  - This is the load-bearing "never re-cluster" rule.
  - **Members follow files. Files are the council's hand-curated input.**
- **Pending-enrichment marker**: a tracked (not gitignored) `.pending-enrichment` file (`constants.py:64`). Scaffold, assign, and unassign drop it (`_write_pending_marker`, `placement.py:326-334`). `mark-enriched` clears it. `reconcile-stamp` refuses to advance while any remain.

## Key decisions

- **Validate-before-write, lock, atomic persistence.** Every op validates fully, then writes under `context_write_lock` (`shared/atomic_io.py:19`). Each artifact is a unique-tmp write through `write_text_atomic` (`helpers.py:167-172`). A second writer waits, then fails with a busy-lock error. Paths are repo-relative POSIX only. JSON is sorted and stable, for byte-identical re-runs.
- **Members derived, never re-clustered.** Placement recomputes members from `symbols.json` over the file union or remainder. Clustering happens exactly once, at build time, in `scaffold_features`.
- **`community-*` ids reserved** (`_RESERVED_ID_PREFIX`, checked in `_validate_placement_id`, `placement.py:340-348`). Hand-scaffolded features cannot collide with a future Leiden re-cluster. `scaffold-feature` rejects them.
- **Enrichment preserved on mutation.** Assign, unassign, and rename touch only `feature.json` and derived files. Merge appends prose under sentinels, so re-merge never clobbers.
- **Derived `INDEX.json`.** No op patches the index. Each op edits `feature.json`, then `rebuild_index` re-derives all rows and `flow_count`. A crash can leave a stale index, and the next op heals it. Legacy curated names migrate once (`_backfill_legacy_metadata`, `indexes.py:185-252`).
- **Scaffold writes the record first.** The id check runs again under the lock. `feature.json` lands before any other file. A failed record write removes the dir the call made. A crash later leaves a feature that `assign-files` can finish (`placement.py:78-96`).
- **Single typed error, exit 2.** All inconsistent conditions raise `FeatureRenameError` (`errors.py:6`). The CLI (`cli/features.py`) is the only I/O and printing boundary. A busy lock exits 1.
- **Section-name gating lives in the CLI, not the domain.** `_CANONICAL_SECTIONS = {"spec","plan","concerns"}` (`cli/features.py:21`) is always writable. Legacy names are update-only. Other names need `--allow-new-section` (`_validate_section_name`, `cli/features.py:227`).
  - The domain `write_section` (`ops.py:345`) accepts any slug-safe section, and its docstring says so.
  - Merge sections are capped to `{"supporting"}` (`constants.py:69`).
- **Parser-artifact filter** (`_is_parser_artifact`, `builder.py:183`). All-`__init__.py` communities with no entry points are dropped at scaffold time.
- **The rank is read from disk, never recomputed.** Both regeneration paths load the same committed `seed-rank.json`: `scaffold_features` (`builder.py:162`) and `rebuild_features_graph` (`indexes.py:386`). Two sources for one fact is how the paths would drift.
- **Stable community slugs, never partition ints.** `rollup_communities` drops `analysis.cluster`'s integer partition ids (`communities.py:88`). Identity comes from what the community contains: dominant feature plus top member. Guarded by `test_communities.py::test_rollup_is_identical_across_partition_renumbering`.
- **Violation severity split** (`ScanViolationSeverity`, `dummyindex/context/enums.py:86`). `ERROR` flips `scan-check`'s exit code.
  - `WARNING` means a check *could not run*: no extraction artifact exists to resolve a `symbolRef`. The scan is unverifiable there, not wrong. Warnings never fail (`cli/scan.py:94-103`).
- **Viewer extras are bounded and cycle-free.** `viewer/extras.py` is stdlib-only, with duplicated tolerant loaders. `domains/features` imports `render_viewer_html`, so importing back would form a cycle.
  - The tier-3 index is hard-capped at 300 KiB (`EXPANSION_BUDGET_BYTES`, `extras.py:25`). The ~11MB symbol graph is never inlined.

## Dependencies

**Upstream (this domain consumes):**

- `map/symbols.json`: the symbol map from the deterministic build (`build/maps.py`). Member derivation reads it two dirs up from `features/` (`_members_for_files`, `placement.py:408`). It tolerates absence.
- The graph-consumption artifacts under `features/`: `seed-rank.json`, `graph-communities.json`, `symbol-graph.json`.
  - Upstream `context/build/communities.py` and `build/graph.py` write them.
  - This domain reads them tolerantly and read-only: `scan/rank.py:52` (seed ordering), `scan/refs.py:81` (`symbolRef` resolution), `viewer/extras.py:173` (tier-2/3 island).
- The source-docs catalog (`domains/source_docs`, `read_catalog`): `docs.py` reads it to link docs to features.
- The call/community **graph** passed into `scaffold_features` (`builder.py:39`). After scaffold, this domain never re-reads it.
- `shared/atomic_io.py`: `write_text_atomic` and `context_write_lock`. `helpers.py` and the ops call them.

**Downstream (consumes this domain):**

- `cli/features.py` is the primary caller of the public surface (`__init__.py:35-59`). It maps `FeatureRenameError` to exit 2 and owns all printing and I/O. `cli/scan.py` binds the scan sub-package directly (`validate_scan` and `load_symbol_ref_index`).
- The **reconcile procedure** (skill `65-reconcile.md`) and the **council** drive scaffold, assign, unassign, merge, and rename. They fold reconciled deltas into the taxonomy. `reconcile-stamp` gates on the `.pending-enrichment` markers this domain drops.
- `context check` and `refresh-indexes` call `rebuild_index`. `check` fails on `IndexRebuild.problems`.
- `context/build/communities.py` imports `rollup_communities` and `GRAPH_COMMUNITIES_FILENAME` from this domain (`communities.py`). It also imports `scan/rank.py`'s `SeedRank`, `RankEntry`, and `SEED_RANK_FILENAME`, to *write* the artifacts the domain later loads.
- The **HTML viewer** (`output/viewer/`) consumes `graph.json`. When `render_viewer_html(scan, features_dir=…)` gets the dir, it also reads the on-disk `graph-communities.json`, `symbol-graph.json`, and `seed-rank.json`.
  - `extras.py` reads them at render time and never imports them. The extras inline as a second bounded data island. So a scan never leaks more of a private codebase than the 300 KiB budget admits.
- GUI callers read the listing through `features-list --json`. Its JSON schema is `tests/fixtures/contract/features-list.json`. The error envelope schema is `error-envelope.json` beside it. The sample index is under `tests/fixtures/features-list/`.

**Cycles:** none. Within the domain, the dependency runs `helpers → models → {docs, ops, placement, indexes, render, builder} → __init__`. The two op families are siblings. No `ops ↔ placement` call edge exists. They share only `helpers`, `models`, `indexes` and `errors`.

All outward reads are read-only. `viewer/extras.py` stays stdlib-only, to keep the `domains/features → output/viewer` import edge one-directional.

## Open questions

- `kind` is documented as `"community"`, with `"entry_point_group"` reserved (`dummyindex/context/domains/features/models.py:64`). No code path emits the latter.
  - `scaffold_feature` hardcodes `kind="community"` even for hand-scaffolded, non-clustered features (`placement.py:67`).
  - So `kind` no longer distinguishes provenance once a feature is hand-created.
  - Is the reserved value still planned, or should hand-scaffolded features carry a distinct kind?
