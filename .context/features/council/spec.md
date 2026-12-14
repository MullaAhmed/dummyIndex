# Multi-agent council — spec

`confidence: INFERRED`

## Intent

For every non-trivial feature, the council runs a fixed sequence of LLM stages. Dev drafts `spec.md`. An architect reorganises `plan.md`. Critics file `concerns.md`. Dev narrates flows. A tree-enrich pass runs last and is on by default. Independent features fan out to parallel Task subagents.

The code in this feature is the **deterministic plumbing** between dispatches. It runs no LLM. From the append-only per-feature logs alone, it computes the earliest incomplete stage across all features. It also computes the dispatch units for that stage: which agent, for which feature, in which role. A crashed or partial run then resumes without redoing finished work.

One stage sits outside this machinery. `council/58-codebase-scan.md` (skill phase 4.8) authors the repo-wide scan at `features/graph.json`. The agent edits the PageRank-ranked deterministic seed. It never invents boxes from a blank page (`dummyindex/skills/council/58-codebase-scan.md:7-17`). Each ranked node is kept, reworked, or dropped. Nodes carry `evidence` and `symbolRef`. Groups come from `features/graph-communities.json`. Caps are 120 nodes and 240 edges, and the aim is 40 to 80 nodes (`dummyindex/skills/council/58-codebase-scan.md:92-104`).

The scan is whole-repo and single-agent, not per-feature. So it is not a `CouncilStage`, and it never appears in `active_stages`. It has no `_council-log.json` entry. Its completion marker is the artifact's own `confidence: INFERRED`. Its feedback loop is `dummyindex context scan-check`, not a critic (`dummyindex/skills/council/58-codebase-scan.md:113-137`).

## User-visible behavior

### `council-batch --next` (frontier)

`dummyindex context council-batch --next` prints the next parallel dispatch frontier (`dummyindex/context/cli/council_batch.py:61-221`). It loads every feature id from `features/INDEX.json` (`dummyindex/context/cli/council_batch.py:50-58`, `dummyindex/context/cli/council_batch.py:146-150`). Repeatable `--feature ID` scopes the run. It then asks the domain for the frontier.

Flags:
- `--next` — required. Absent is a usage error (`dummyindex/context/cli/council_batch.py:90-91`).
- `--depth light|standard|deep` — canonical effort selector. `--mode` is a back-compat alias. Passing **both** is rejected (`dummyindex/context/cli/council_batch.py:106-113`).
- `--cap N` — feature-granular unit cap, default `8`. A non-integer prints an error and returns `2` (`dummyindex/context/cli/council_batch.py:120-127`).
- `--no-tree-enrich` — drops the stage-5 tree pass. The pass is **on by default** in every depth (`dummyindex/context/cli/council_batch.py:101-105`). `--tree-enrich` stays as an accepted no-op for older callers. The domain takes `tree_enrich` as a required keyword. The default lives only at the CLI boundary.
- `--json` — machine-readable payload instead of the human listing.
- `--feature ID --force` — scoped forced re-council. `--force` without any `--feature` is a usage error (`dummyindex/context/cli/council_batch.py:93-99`).

**Depth and error handling.** The CLI validates the depth flag first, against `CouncilMode` values. An unknown value prints `error: --depth/--mode must be light|standard|deep, got <value>` and returns `2` (`dummyindex/context/cli/council_batch.py:113-119`).

Only then does it call `resolve_depth(repo_root/".context", DepthCommand.BUILD, depth_flag)` (`dummyindex/context/cli/council_batch.py:129-137`). The flag is already valid. So a `ConfigError` there can only mean a malformed `config.json`. The CLI prints it verbatim as `error: <exc>` and returns `2`. Precedence inside `resolve_depth`: the flag, then `config.command_depths[build]`, then `config.mode`, then `standard` (`dummyindex/context/domains/config.py:460-479`). The flag is a one-run override and is never written to config.

Unknown `--feature` ids print `error: unknown --feature id(s): ...` and return `2` (`dummyindex/context/cli/council_batch.py:152-160`). A missing `features/INDEX.json` prints an error that points to `dummyindex ingest` and returns `2` (`dummyindex/context/cli/council_batch.py:138-144`).

Output shapes:
- Human: a header `council-batch: stage N — K parallel unit(s) (dispatch concurrently, barrier, then re-run --next):`. Then one `  feature_id: role → subagent_type [framework]` line per unit (`dummyindex/context/cli/council_batch.py:213-220`). A forced run first prints `council-batch: forced re-council for: <ids>` (`dummyindex/context/cli/council_batch.py:208-209`). When every active stage is done, it prints `council-batch: all features complete for this mode.` and returns `0` (`dummyindex/context/cli/council_batch.py:210-212`).
- `--json`: `{ "complete": bool, "stage": int|null, "mode": str, "cap": int, "forced": [ids], "units": [unit, ...] }` (`dummyindex/context/cli/council_batch.py:192-206`).

Before dispatching, it warns on stderr when **more than half** the scoped features have enrichment artifacts but empty logs. That is the pre-v0.20 shape. The frontier would re-run those features and clobber them (`dummyindex/context/cli/council_batch.py:25-47`, `needs_artifact_backfill`).

### `council-log`

`dummyindex context council-log --feature ID --stage N --agent NAME --status STATUS [--note ...]` appends one audit entry. It validates the status, a non-negative stage, and an agent name with no `/`. It holds the write lock and refuses an unreadable log. The entry goes to `features/<id>/council/_council-log.json` via `append_log` (`dummyindex/context/domains/council.py:80-133`).

The `council-log backfill [--feature ID]` subverb synthesises `complete` entries. It targets stages whose council-authored artifacts exist on disk but have no log records. A pre-v0.20 index is then not wrongly rescheduled from stage 1 (`dummyindex/context/domains/council.py:236-272`, `dummyindex/context/cli/council.py:82-147`).

### `dev-pick`

The dev-stage picker decides which stack-specialist persona writes a feature's docs. It is deterministic and first-match-wins over the `_RULES` precedence table (`dummyindex/context/domains/dev_pick.py:234-267`). Inputs: the feature's file list and the repo's harvested dependency tokens. The constant-true fallback rule always returns a persona. The pick also carries an ordered `fallbacks` ladder. The orchestrator tries it when the primary subagent is not installed (`dummyindex/context/domains/dev_pick.py:36-56`).

## Contracts

Batch frontier (`dummyindex/context/domains/council_batch.py`):
- `class CouncilStage(IntEnum)` — `SPECIFY=1, PLAN=2, CRITIQUE=3, FLOW=4, TREE=5` — `dummyindex/context/domains/council_batch.py:30-37`
- `class CouncilMode(str, Enum)` — `LIGHT, STANDARD, DEEP` — `dummyindex/context/domains/council_batch.py:40-45`
- `active_stages(mode, *, tree_enrich) -> tuple[CouncilStage, ...]` — `dummyindex/context/domains/council_batch.py:62-77`
- `earliest_incomplete_stage(features_dir, feature_ids, *, mode, tree_enrich) -> Optional[CouncilStage]` — `dummyindex/context/domains/council_batch.py:90-109`
- `force_recouncil(features_dir, feature_ids, *, mode, tree_enrich) -> tuple[str, ...]` — `dummyindex/context/domains/council_batch.py:112-135`
- `next_batch(features_dir, repo_root, feature_ids, *, mode, cap, tree_enrich) -> Batch` — `dummyindex/context/domains/council_batch.py:247-285`
- `@dataclass(frozen=True) class DispatchUnit(feature_id, stage, role, subagent_type, framework)` + `to_dict()` — `dummyindex/context/domains/council_batch.py:164-181`
- `@dataclass(frozen=True) class Batch(complete, stage, units)` — `dummyindex/context/domains/council_batch.py:184-190`
- `CRITIC_ROSTER: dict[CouncilMode, tuple[tuple[str, str], ...]]` — `dummyindex/context/domains/council_batch.py:51-59`

The dispatch-unit JSON has one entry per `units[]` (`DispatchUnit.to_dict`, `dummyindex/context/domains/council_batch.py:174-181`):
```json
{ "feature_id": "auth", "stage": 1, "role": "dev",
  "subagent_type": "Backend Architect", "framework": "FastAPI" }
```
`stage` is the int wire form of `CouncilStage`. `role` doubles as the `council-log --agent` value and the persona-file selector. `framework` is non-null only for dev-authored stages (specify, flow, tree). It is `null` for architect and critic units.

**Stage ordering** (`active_stages`, `dummyindex/context/domains/council_batch.py:62-77`): always `SPECIFY`. `STANDARD` and `DEEP` add `PLAN`, then `CRITIQUE`. Then `FLOW`. `TREE` is appended whenever `tree_enrich` is set. The CLI sets it **on by default** (opt out with `--no-tree-enrich`). So stage 5 is part of every depth, including `light`.

The frontier advances strictly in this order. A stage is the frontier only if at least one pipeline feature has not completed it (`dummyindex/context/domains/council_batch.py:90-109`). A feature joins a stage only once its prior active stage is complete (`_feature_ready_for`, `dummyindex/context/domains/council_batch.py:147-161`).

Council audit log (`dummyindex/context/domains/council.py`):
- `append_log(features_dir, *, feature_id, stage, agent, status, note=None, now=None) -> LogEntry` — `dummyindex/context/domains/council.py:80-133`
- `read_log(features_dir, feature_id) -> list[LogEntry]` — `dummyindex/context/domains/council.py:148-168`
- `is_stage_complete(features_dir, feature_id, stage) -> bool` — `dummyindex/context/domains/council.py:171-188`
- `append_reset_marker(features_dir, feature_id, *, now=None) -> LogEntry` — `dummyindex/context/domains/council.py:195-212`
- `is_standalone_complete(features_dir, feature_id) -> bool` — `dummyindex/context/domains/council.py:215-233`
- `backfill_log_from_artifacts(features_dir, feature_id, *, now=None) -> tuple[int, ...]` — `dummyindex/context/domains/council.py:236-272`
- `needs_artifact_backfill(features_dir, feature_id) -> bool` — `dummyindex/context/domains/council.py:275-286`
- `latest_status(features_dir, feature_id, stage, agent) -> Optional[str]` — `dummyindex/context/domains/council.py:312-322`. It delegates to the shared `last_matching` (`dummyindex/context/domains/log_scan.py:16-31`).
- `@dataclass(frozen=True) class LogEntry(timestamp, stage, agent, status, note)` + `to_dict()` — `dummyindex/context/domains/council.py:62-77`
- `class CouncilLogError(ValueError)` — `dummyindex/context/domains/council.py:58-59`

Dev picker (`dummyindex/context/domains/dev_pick.py`):
- `pick_dev(*, feature_files, dep_tokens) -> DevPick` — `dummyindex/context/domains/dev_pick.py:253-267`
- `harvest_dep_tokens(repo_root) -> frozenset[str]` — `dummyindex/context/domains/dev_pick.py:300-319`
- `read_feature_files(features_dir, feature_id) -> tuple[str, ...]` — `dummyindex/context/domains/dev_pick.py:322-331`
- `@dataclass(frozen=True) class DevPick(persona_id, subagent_type, framework, fallbacks)` + `to_dict()` — `dummyindex/context/domains/dev_pick.py:95-113`
- `class SubagentType(str, Enum)` / `class PersonaId(str, Enum)` — `dummyindex/context/domains/dev_pick.py:21-33`, `dummyindex/context/domains/dev_pick.py:59-69`
- `class DevPickError(ValueError)` — `dummyindex/context/domains/dev_pick.py:116-117`

Effort resolution (`dummyindex/context/domains/config.py`):
- `resolve_depth(context_dir, command, depth_flag) -> CouncilMode` — `dummyindex/context/domains/config.py:460-479`. It is the single seam every depth caller shares. It raises `ConfigError` on an invalid flag or malformed `config.json`.

## Examples

```bash
# Next parallel frontier for the standard-mode pipeline, machine-readable.
dummyindex context council-batch --next --json
# -> {"complete": false, "stage": 1, "mode": "standard", "cap": 8,
#     "forced": [], "units": [{"feature_id":"auth","stage":1,"role":"dev",
#     "subagent_type":"Backend Architect","framework":"FastAPI"}, ...]}

# Record a dev stage-1 invocation's lifecycle.
dummyindex context council-log --feature auth --stage 1 --agent dev --status started
dummyindex context council-log --feature auth --stage 1 --agent dev --status complete
```

Happy-path trace: scoped forced re-council of one already-complete feature, `dummyindex context council-batch --next --feature auth --force`.

1. Flags parse: `feature_values=("auth",)`, `force=True`, `--next` present (`dummyindex/context/cli/council_batch.py:61-99`).
2. `auth` resolves against `INDEX.json`. The depth flag is absent, so `resolve_depth(.., BUILD, None)` runs. It returns `command_depths[build]`, else `config.mode`, else `standard` (`dummyindex/context/cli/council_batch.py:129-137`).
3. `force_recouncil(features_dir, ("auth",), mode=..., tree_enrich=False)` runs (`dummyindex/context/domains/council_batch.py:112-135`). `auth` has no incomplete active stage. So it gets a stage-0 `recouncil` reset marker, and `forced=("auth",)` (`dummyindex/context/domains/council.py:195-212`).
4. `next_batch` recomputes the frontier. Entries before the marker no longer count (`dummyindex/context/domains/council.py:171-188`). So `auth` re-surfaces at `SPECIFY` with one dev unit.
5. Output: `council-batch: forced re-council for: auth`, then `council-batch: stage 1 — 1 parallel unit (...)`, then `  auth: dev -> <subagent> [<framework>]` (`dummyindex/context/cli/council_batch.py:208-220`). Re-running mid-run is idempotent. `auth` now has an incomplete stage, so `force_recouncil` leaves it alone (`dummyindex/context/domains/council_batch.py:127-135`).
