# Multi-agent council — plan

`confidence: INFERRED`

## Bounded context

This feature is the **deterministic frontier engine** for the council pipeline. The key boundary is one computation: given the per-feature audit logs on disk, what fires next? Everything else (which persona, which mode, which error) hangs off that. The engine runs **no LLM**. It is the plumbing the council skill calls between LLM dispatches.

The boundary has two sides.
- **Inside (pure):** `council_batch.py` (frontier), `council.py` (log, predicate), `dev_pick.py` (author picker), `log_scan.py` (shared scan), and the audit twin under `audit/`. No process owns run state. The log on disk **is** the state.
- **Outside (I/O and orchestration):** the two CLI wrappers (`cli/council_batch.py`, `cli/council.py`) own all file I/O and stdout. The council skill orchestrator owns the dispatch loop. The frontier engine never reads argv, never prints, and never launches an agent.

## Where it lives

Three domain modules under `dummyindex/context/domains/`. All are LLM-free.
- `council.py` — per-feature audit log: append, read, completion predicate, and reset, standalone, and backfill sentinels.
- `council_batch.py` — stage frontier and dispatch-unit expansion. This answers "what fires next".
- `dev_pick.py` — stack-specialist author picker. It also holds the manifest and `feature.json` I/O it routes on.

CLI wrappers are the only I/O boundary: `cli/council_batch.py` (`council-batch --next`) and `cli/council.py` (`council-log` and `backfill`). Effort resolves through the shared seam `config.resolve_depth` (`dummyindex/context/domains/config.py:460-479`). A ported twin of the resumption log serves the on-demand audit panel at `audit/log.py` (alphabet `audit/enums.py`, errors `audit/errors.py`). Per-feature logs persist at `.context/features/<id>/council/_council-log.json`. Tests: `tests/context/domains/{test_council_batch,test_council_cli,test_dev_pick,test_log_scan}.py` and `audit/test_audit_domain.py`.

## Architecture in three sentences

`cli/council_batch.py:run` (`dummyindex/context/cli/council_batch.py:61-221`) parses flags, validates the depth flag, and resolves effort with `resolve_depth`. `council_batch.next_batch` (`dummyindex/context/domains/council_batch.py:247-285`) computes the frontier purely from the logs on disk, then expands ready features into `DispatchUnit`s. The dominant pattern is a stateless frontier, recomputed on every `--next` call from the log that agents append via `council-log`.

## Patterns (named, with where they live)

- **Frontier / work-queue.** The dispatchable set is never stored. It is recomputed each call: earliest incomplete active stage, paired with features ready for it. Lives in `next_batch` (`dummyindex/context/domains/council_batch.py:247-285`) over `earliest_incomplete_stage` (`dummyindex/context/domains/council_batch.py:90-109`). The work-queue is implicit. The queue **is** the diff between the active-stage sequence and the logs.
- **Per-feature log as state (event-sourced completion).** There is no run object. `_council-log.json` is an append-only event stream, and every predicate is a fold over it. Lives in `is_stage_complete` (`dummyindex/context/domains/council.py:163-180`). It replays entries and derives completion. It does not read a stored flag.
- **Resume-by-recomputation.** An interrupted run resumes by re-running `--next`. The frontier converges on the same next move, because it is a pure function of the log. Lives in the chain from `next_batch` to `is_stage_complete`. Confirmed by the HIGH-confidence orchestration doc `dummyindex/skills/council/22-parallel-dispatch.md:52-56` ("`--next` is stateless beyond the per-feature `_council-log.json`").
- **Reset-by-marker, not by-delete.** A forced re-council appends a stage-0 sentinel. Predicates ignore everything before the **latest** marker. History is kept, but completion is cleared. Lives in `_is_reset_marker` and the truncation loop in `is_stage_complete` (`dummyindex/context/domains/council.py:163-180`). `append_reset_marker` writes it (`dummyindex/context/domains/council.py:187-204`).
- **First-match-wins precedence table.** The author persona is a deterministic table walk, not a heuristic score. Lives in `pick_dev` over `_RULES` (`dummyindex/context/domains/dev_pick.py:253-267`). A constant-true terminal rule guarantees a persona.
- **Deliberate copy over shared base (audit twin).** The audit panel needs the same atomic-append and "every started finished" shape, but under a different key. So the log is ported verbatim (`audit/log.py`) rather than abstracted. Only the pure scan helper `log_scan.last_matching` is genuinely shared.

## Dependencies

**Upstream (this feature reads):**
- `features/INDEX.json` — the pipeline's feature universe. `run` loads every id from it (`dummyindex/context/cli/council_batch.py:138-150`). A missing INDEX is a hard usage error ("Run `dummyindex ingest` first").
- `config.resolve_depth` and `config.json` — the effort seam (`dummyindex/context/domains/config.py:460-479`). It resolves mode under a fixed precedence (see Key decisions).
- Each feature's `feature.json` file list and the repo's harvested dependency tokens. These are the inputs `dev_pick.pick_dev` routes on (`harvest_dep_tokens`, `dummyindex/context/domains/dev_pick.py:300-319`; `read_feature_files`, `dummyindex/context/domains/dev_pick.py:322-331`).

**Downstream (this feature feeds):**
- The **council skill orchestrator**, the sole consumer of `Batch`. It loops `council-batch --next` until `Batch.complete`. It dispatches **one Task per unit in one message**: parallel, barrier, repeat. It inlines the persona body keyed on `role`. Each agent self-logs via `council-log` (HIGH-confidence contract: `dummyindex/skills/council/22-parallel-dispatch.md:9-23`). `subagent_type` and `framework` on each `DispatchUnit` are wire instructions for that orchestrator.
- The **SessionStart plan-update hook**, outside this feature. It reads the per-feature `.hash` resume signal alongside the log. It decides what is stale.

## Data model

`_council-log.json` (`council.py` log schema, append-only, atomic `tmp`+`replace` writes — `dummyindex/context/domains/council.py:134-136`):
```
{ "schema_version": 1, "feature_id": "<id>",
  "entries": [ { "timestamp", "stage", "agent", "status", "note" }, ... ] }
```

- **stage** — `CouncilStage(IntEnum)` `SPECIFY=1, PLAN=2, CRITIQUE=3, FLOW=4, TREE=5` (`dummyindex/context/domains/council_batch.py:30-37`). Stage 0 is reserved for sentinel markers.
- **status** — `started | complete | failed | skipped` (`dummyindex/context/domains/council.py:21`). A stage is *complete* only if every agent that `started` it reached `complete` or `skipped` (`is_stage_complete`, `dummyindex/context/domains/council.py:163-180`).
- **sentinels** — `recouncil` with note `force-recouncil` is the stage-0 reset marker (`dummyindex/context/domains/council.py:27-28`). `backfill` with note `backfilled-from-artifacts` is a synthetic completion (`dummyindex/context/domains/council.py:32-33`). A stage-0 `complete` note prefixed `standalone` exempts an Outcome-C feature entirely (`is_standalone_complete`, `dummyindex/context/domains/council.py:207-225`). Completion predicates ignore everything before the latest reset marker, so a forced re-council starts a fresh run. The log stays the full audit trail (`dummyindex/context/domains/council.py:163-180`).

**Resume state** is the log itself, plus a separate content `.hash` per feature. The SessionStart plan-update hook compares that hash, outside this feature. There is no in-memory run state. `latest_status` (`dummyindex/context/domains/council.py:304-314`) reads the last entry for one `(stage, agent)` pair. It uses the shared `log_scan.last_matching` scan, which `audit/log.py` reuses byte-identically.

**Stage machine, mode to active stages** (`active_stages`, `dummyindex/context/domains/council_batch.py:62-77`): `light` = specify + flow. `standard` and `deep` add plan + critique. `tree` is appended whenever `tree_enrich` is set. `dummyindex/context/cli/council_batch.py:101-105` sets it **on by default**. `--no-tree-enrich` opts out, and `--tree-enrich` is an accepted no-op. So stage 5 runs in every depth, `light` included. **Critic roster** (`CRITIC_ROSTER`, `dummyindex/context/domains/council_batch.py:51-59`): light none, standard one (security), deep three (database, security, product). **Dispatch-unit expansion** (`_units_for_feature`, `dummyindex/context/domains/council_batch.py:213-244`): specify, flow, and tree give one dev unit. Plan gives one architect unit (`SubagentType.BACKEND`). Critique gives one unit per roster critic.

**Dev-pick resolution** (`pick_dev`, `dummyindex/context/domains/dev_pick.py:253-267`): first-match-wins over the `_RULES` precedence table (`dummyindex/context/domains/dev_pick.py:234-250`). It keys on the file list and the repo's harvested dependency tokens. The constant-true fallback rule guarantees a persona. `DevPickError` is reserved for a malformed table, not a miss. Each pick carries an ordered `fallbacks` ladder for when the primary subagent is not installed (`dummyindex/context/domains/dev_pick.py:36-56`).

## Key decisions

- **Decided the frontier is stateless because the log must survive a crash, manual edit, or partial dispatch.** With no in-memory run state, every `--next` call recomputes the same next move. So resumption needs no special handling. `is_stage_complete` is a pure fold over the log (`dummyindex/context/domains/council.py:163-180`). `next_batch` takes only on-disk inputs (`dummyindex/context/domains/council_batch.py:247-285`).
- **Decided "complete = every started agent finished" because partial batches must re-surface only unfinished work.** A lone `started` or `failed` keeps the stage on the frontier. The re-run targets only the unfinished agents. That gives resumption without redoing finished work (`is_stage_complete`, `dummyindex/context/domains/council.py:163-180`; `_feature_ready_for`, `dummyindex/context/domains/council_batch.py:147-161`).
- **Decided forced re-council appends a marker because the log is the audit trail.** `force_recouncil` (`dummyindex/context/domains/council_batch.py:112-135`) appends a stage-0 `recouncil` marker via `append_reset_marker` (`dummyindex/context/domains/council.py:187-204`). It resets **only** features with no incomplete active stage (`dummyindex/context/domains/council_batch.py:127-135`). So firing it mid-run is idempotent, and the loop converges.
- **Decided `--force` requires `--feature` because a forced re-council is inherently scoped.** Re-running every feature is destructive to in-flight work. It is almost never the intent. `run` rejects `--force` with no `--feature` up front, as a usage error (`dummyindex/context/cli/council_batch.py:93-99`).
- **Decided to validate the depth flag before `resolve_depth`, then surface the real `ConfigError`, because the two failures have different causes.** The old single catch-all conflated them. `run` checks `depth_flag` against `CouncilMode` values first (`dummyindex/context/cli/council_batch.py:113-119`). The flag is now known good. So a `ConfigError` from `resolve_depth` can only mean a malformed `config.json`. The CLI prints that error verbatim: `error: <exc>`, return `2` (`dummyindex/context/cli/council_batch.py:132-137`). It no longer reprints the `--depth/--mode must be light|standard|deep` message. This is the recent behavioural change, and the misleading catch-all is gone.
- **Decided effort resolves through one shared seam because per-command depth must resolve identically everywhere.** `resolve_depth` (`dummyindex/context/domains/config.py:460-479`) gives precedence: flag, then `command_depths[build]`, then `config.mode`, then `standard`. `audit/workspace.py` delegates to the same function. The flag is a one-run override, never written to config.
- **Decided to backfill from artifacts because pre-v0.20 indexes have curated docs but empty logs.** The frontier would reschedule and clobber them. `backfill_log_from_artifacts` (`dummyindex/context/domains/council.py:228-264`) synthesises `complete` entries for stages whose enriched, non-stub artifacts exist. It never touches a stage that already has any entry. The CLI warns when **more than half** the scoped features need it (`dummyindex/context/cli/council_batch.py:25-47`, `needs_artifact_backfill`, `dummyindex/context/domains/council.py:267-278`).
- **Decided to honour `cap` at feature granularity because a feature's critic units must never straddle two batches.** `next_batch` breaks before adding a feature that would overshoot `cap`. It never splits a feature's units, even when the first feature alone overshoots (`dummyindex/context/domains/council_batch.py:283-284`).
- **Decided to serialize `subagent_type` as `.value`.** On Python 3.11+, `str()` on a `(str, Enum)` member returns the enum repr, not the agent name. That is wrong on the wire (`dummyindex/context/domains/council_batch.py:193-210`, `dummyindex/context/domains/dev_pick.py:104-113`).
- **Decided to port the council log into `audit/log.py` rather than abstract a shared base.** The audit panel needs the same shape but a different key (`round`/`persona`). A deliberate copy keeps the two pipelines decoupled. Only the pure scan helper (`log_scan.last_matching`) is genuinely shared.

## Open questions

- Stage 5 (`TREE`) is dev-authored in `_units_for_feature` (`dummyindex/context/domains/council_batch.py:213-244`). But `_ARTIFACT_STAGE_DOCS` backfill covers only stages 1–4 (`dummyindex/context/domains/council.py:48-52`). Whether tree-enrich is ever backfillable is unclear from this module alone.
- `next_batch` breaks on the first feature that would overshoot `cap`. It scans no further in that stage (`dummyindex/context/domains/council_batch.py:283`). So fairness across features follows `INDEX.json` order. This is intentional, but ordering is the only lever.
- The `.hash` resume signal is consulted by the drift hook outside this feature. Whether a forced re-council should also touch it is not decidable from this module.
