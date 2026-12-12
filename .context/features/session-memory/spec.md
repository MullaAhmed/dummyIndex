# Session memory & drift signal — spec

`confidence: INFERRED`

## Intent

A fresh Claude Code session starts blind. It knows nothing of the last session, whether `.context/` still matches the code, or the instructions the user already repeated. Deterministic, hook-driven code closes all three gaps. It never calls a model or writes prose.

It keeps a four-tier markdown handoff store. The agent authors entries; the CLI only relocates them. It flags features whose docs fell behind their source. It reports this at session start and blocks exit once when the session caused it.

It also mines host transcripts for recurring corrections about named skills. A bounded policy line then reaches every prompt, so the user does not repeat a correction a third time.

Persisted state is user-owned markdown or a gitignored per-machine cache. Every hook exits 0, so a broken install goes silent.

## User-visible behavior

Transcript directory names encode Windows drive colons as dashes. Captured paths are sanitized lexically, in their own POSIX or Windows flavor. In-repo paths become relative. Foreign or escaping paths are redacted without filesystem access.

### CLI surface

`dummyindex context memory {session-start|roll|init|nudge|breadcrumb|mine|prompt-context}` (`dummyindex/context/domains/memory/enums.py:17-26`, dispatched at `dummyindex/context/cli/memory.py:53-173`), plus `dummyindex context plan-update` (`dummyindex/context/cli/plan_update.py:44-74`) and `dummyindex context drift-ack` (`dummyindex/context/cli/drift_ack.py:33-198`).

Every verb accepts `--path`/`--root` via `parse_path_and_root`. Leftover arguments exit 2 (`dummyindex/context/cli/memory.py:75-78`). An unknown verb exits 2 (`dummyindex/context/cli/memory.py:69-73`).
### Tier store

`roll`, `breadcrumb` and `nudge` write under `context_write_lock`. The two hooks wait 5 s, then fail open (`dummyindex/context/domains/memory/roll.py:66-69`, `dummyindex/context/domains/memory/breadcrumb.py:52-59`, `dummyindex/context/domains/memory/nudge.py:64-72`, `tests/context/domains/memory/test_memory_locking.py`).

- **`init`** — creates `.context/session-memory/` with one stub per `MemoryTier`: `now.md`, `recent.md`, `archive.md`, `core-memories.md`. Each stub gets its `TIER_HEADINGS` H1. Re-runs are idempotent: an existing tier file is never rewritten (`dummyindex/context/domains/memory/store.py:17-32`, `dummyindex/context/domains/memory/enums.py:8-14,34-39`).
- **`roll`** — moves `now.md` sections dated before today into `recent.md`. It moves `recent.md` sections older than `recent_keep_days=7` into `archive.md`. Undated sections stay put. Survivors re-sort newest-date-first, with undated last. A no-move run returns early and leaves all three files byte-identical (`dummyindex/context/domains/memory/roll.py:45-120`, early return at `dummyindex/context/domains/memory/roll.py:93-94`). It prints `memory roll: now→recent N, recent→archive M` (`dummyindex/context/cli/memory.py:163-173`).
- **`session-start`** — prints a `=== HANDOFF ===` plus `=== MEMORY ===` block. The block holds the body below the title of `now.md`, the first 1500 chars of `recent.md`, and all of `core-memories.md`. It is capped at 4000 chars total (`dummyindex/context/domains/memory/emit.py:16-17,33-61`). It is silent when `<root>/.remember/` exists (`dummyindex/context/domains/memory/detect.py:8-15`) or all three tiers are empty (`dummyindex/context/domains/memory/emit.py:40-44`). It prints only that block (`dummyindex/context/cli/memory.py:145-149`).
- **`breadcrumb`** (PreCompact) — prepends a `## <YYYY-MM-DD HH:MM> | <branch> (auto-breadcrumb)` section to `now.md`. It uses `git diff --numstat HEAD` and transcript turn and subagent counts. It lists at most 8 changed files, then `+k more`. If the newest section already carries the `(auto-breadcrumb)` tag, it is replaced in place, not stacked (`dummyindex/context/domains/memory/breadcrumb.py:30-59,102-135`).
- **`nudge`** (Stop) — prints a single-shot `additionalContext` JSON. It asks the agent to *offer* a handoff, never to save one. It prints only when all of these hold:
  - no `.remember/` directory;
  - not already nudged this session;
  - no non-breadcrumb handoff dated today at the top of `now.md`;
  - the transcript exists and the session is significant.

  Significant means any subagent file, or at least 40 000 main-thread output tokens (`dummyindex/context/domains/memory/nudge.py:24-34,75-84,108-139`).

### Drift report

`plan-update` prints a `## .context/ drift report` body, or nothing when clean. It always exits 0 (`dummyindex/context/cli/plan_update.py:44-74`). `--json` replaces the prose with a stable machine envelope: `{"edited": [...], "anchored": {"unassigned_new_files", "awaiting_enrichment", "drifted_features"}, "suppressed": N, "acked": N}`. Exit stays 0, and plain mode stays byte-identical (`dummyindex/context/cli/plan_update.py:3-7,46-47`, `_json_envelope` `:103-114`).

Five markdown sections appear, each only when non-empty (`dummyindex/context/drift.py:242-284`):

- **mtime drift** per feature, under an `### Edited since docs` header (`_render_mtime_section`, `dummyindex/context/drift.py:301-339`).
- **new files in no feature** (`dummyindex/context/drift.py:342-356`).
- **features awaiting enrichment** (`dummyindex/context/drift.py:359-373`).
- **features with committed modifications** (`dummyindex/context/drift.py:376-392`). These are the commit-anchored signals mtime cannot see. They are de-duplicated against the mtime `by_feature()` keys (`DriftReport.by_feature` at `dummyindex/context/drift.py:75-79`). Its text names `reconcile-stamp --feature <id>`.
- **unreadable feature records** (`dummyindex/context/drift.py:417-430`). Their files are not checked for drift.

Each (feature, file) pair is classified by a **v2 basis → legacy basis → manifest → mtime chain** (`compute_drift`, `dummyindex/context/drift.py:112-239`). A feature with a committed v2 basis (`features/<id>/basis.json`) decides on its own. Only `reconcile-stamp --feature` writes it, as LF-normalized blob shas (`dummyindex/context/build/doc_basis.py:46-48`, `dummyindex/context/build/doc_basis.py:67-97`, `dummyindex/context/build/reconcile.py:541-595`). An equal sha means history moved under the index. That row is **suppressed**, counts in `DriftReport.suppressed_count`, and renders only as a one-line note. A different sha is a real edit (`dummyindex/context/drift.py:145-149`, `dummyindex/context/drift.py:187-193`, `tests/context/test_drift_basis_v2.py:55-90`).

A feature without a v2 basis uses the legacy `cache/doc-basis.json` entry and the raw blob sha (`_read_doc_basis`, `dummyindex/context/drift.py:194-200`, `dummyindex/context/drift.py:449-479`). Pairs with neither use the manifest sha256 check (`_content_unchanged`, `dummyindex/context/drift.py:514-526`). Then mtime decides. The source must be newer than the **oldest** core doc, so one fresh doc never clears a row (`_docs_fresh_mtime`, `dummyindex/context/drift.py:395-404`). Unreadable bytes and absent caches fall through to the next tier, so the conservative direction wins.

An owned file that the basis knows and that no longer exists is drift. It stays a row until acked (`dummyindex/context/drift.py:221-226`). Still-valid **acks** drop their rows last (`_drop_acked_rows`, `dummyindex/context/drift.py:482-511`), counted in `acked_count`. Both counters are informational and never render as drift (`DriftReport`, `dummyindex/context/drift.py:47-79`).

`plan-update` also writes the gitignored statusline badge, best-effort (`dummyindex/context/cli/plan_update.py:15-29`). The badge is **labeled**. It reads `[ctx ✓]` when clean, else `[ctx: E edited · A anchored]`. E counts distinct edited files. A counts unassigned, awaiting, unreadable-record, and extra drifted features. Zero segments are omitted (`compute_badge`, `dummyindex/context/drift.py:82-109`).

### Drift acks

`dummyindex context drift-ack` records "this row is known-good" judgements. They are append-only entries in the committed `.context/drift-acks.json`. A legacy `cache/drift-acks.json` is read only while the committed file is absent (`dummyindex/context/domains/drift_acks.py:20-41`). Three modes are mutually exclusive, and mixing them is exit 2 (`dummyindex/context/cli/drift_ack.py:3-9`, `dummyindex/context/cli/drift_ack.py:194-198`). Writes hold `context_write_lock` (`dummyindex/context/cli/drift_ack.py:59`, `dummyindex/context/cli/drift_ack.py:142`).

- **record** — `--feature ID [--path REL] [--reason TEXT]`. Without `--path`, every currently drifting file of the feature is acked. A `--path` that matches no drift exits 1 and records nothing (`_record`, `dummyindex/context/cli/drift_ack.py:91-178`).
- `--list [--feature ID]` and `--clear`.

Each entry `{feature_id, path?, acked_sha, reason?, ts}` suppresses its drift row only while the file's current sha equals `acked_sha`. That sha is the git blob sha on-git or the content sha256 off-git. A removed file uses `deleted` (`DELETED_ACK_SHA`). Any edit therefore expires the dismissal (`dummyindex/context/drift.py:213-219`). The domain is policy-free: `read_acks` `dummyindex/context/domains/drift_acks.py:33-41`, `append_ack` `:62-87`, `clear_acks` `:90-100`, `drop_feature_acks` `:103-110`. Suppression semantics live entirely in `dummyindex/context/drift.py`.

### Reconcile gate

The gate emits a Stop `{"decision":"block", …}` at most once per session. It fires only when four things hold. A discovered `.context/` root is stale in a gate-relevant way. The session did real work. It plausibly edited source. The drift is attributable to this session's edits (`dummyindex/context/reconcile_gate.py:289-370`).

- **Gate-relevant** means any of `unassigned_new_files`, `awaiting_enrichment`, or `drifted_features`. This holds regardless of anchor. Mtime `rows` count only in an anchor-less repo (`_gate_relevant`, `dummyindex/context/reconcile_gate.py:271-286`).
- **Source-drift** is true when a subagent edited a file (`subagent_edit_count > 0`). It is also true when the main thread edited a path outside the shared non-source footprint (`_session_drifted_source`, `dummyindex/context/reconcile_gate.py:239-257`).
- **Attribution** — `partition_session_drift` keeps only drift on paths this session edited. A feature counts when one of its files was edited. The rest becomes an advisory `systemMessage`, or is appended to the block reason (`dummyindex/context/reconcile_gate.py:341-370`, `dummyindex/context/reconcile_scope.py:13-78`, `dummyindex/context/reconcile_scope.py:81-98`).

Block-once uses `stop_hook_active` plus a persisted per-session memo (`dummyindex/context/reconcile_gate.py:202-226`). `.context/config.json` with `"auto_council": false` opts a root out (`dummyindex/context/reconcile_gate.py:32-45`). Submodule indexes are covered (`discover_context_roots`, `dummyindex/context/reconcile_gate.py:48-64`). A missing or unreadable transcript yields an advisory `systemMessage` when a session id exists. It spends the memo and is not a hard allow (`dummyindex/context/reconcile_gate.py:319-332`). A headless run with no session id hard-allows.

### Skill-compliance feedback

Two verbs turn "the user keeps telling me to use skill X" into a policy line on every later prompt.

- **`mine`** (SessionStart, silent). The hook redirects stdout to `/dev/null` (`dummyindex/context/hooks.py:174-185`). It scans this repo's main transcripts across every local Claude profile. It rewrites the gitignored cache `.context/cache/skill-feedback.json`. A bare `except Exception: pass` wraps it and it returns 0, so it never blocks SessionStart (`dummyindex/context/cli/memory.py:81-88`).
- **`prompt-context`** (UserPromptSubmit, second hook entry at `dummyindex/context/hooks.py:123-134`). It reads hook JSON from stdin. It extracts any directive in *this* prompt, merges it with the cache, and prints a `UserPromptSubmit` `additionalContext` payload with `suppressOutput: true`. It is fail-open. It prints nothing unless a non-empty policy body renders, so a partial JSON line is impossible (`dummyindex/context/cli/memory.py:90-122`).

What counts as a correction is a high-precision grammar, not classification (`dummyindex/context/domains/memory/miner/corrections.py:35-101`). It matches three shapes:

- direct requests (`use the X skill`);
- requirements (`you need to use the X skill`);
- complaints (`why are you not using the X skill`, `you never invoke the X skill`, `I have to keep telling you to use the X skill`).

Revocations (`don't use the X skill`, `stop the X skill`, and the fixed phrases `normal mode` / `stop adhd mode` / `turn off adhd mode`) reset the counter. Fenced code, inline code, and quoted spans are stripped first. Telling Claude *about* the phrase therefore does not register (`dummyindex/context/domains/memory/miner/corrections.py:103-107,126-129`). Every ADHD alias normalizes to `i-have-adhd` (`dummyindex/context/domains/memory/miner/corrections.py:111,115-123`).

Only rows that are genuine external human prompts are read. A row needs `type == "user"` and `userType == "external"`. It must have none of `isMeta`, `isSidechain`, `isCompactSummary`, `isVisibleInTranscriptOnly`, or `synthetic`. An `origin.kind` of `human` is required when present. Its `cwd` must resolve to this repo (`dummyindex/context/domains/memory/miner/scan.py:175-228,244-279`). Subagent transcripts are excluded. Only root-level JSONLs are read (`iter_main_transcript_files`, `dummyindex/context/domains/memory/miner/scan.py:72-77`).

Thresholds a user can observe:

- two distinct post-revocation events promote a skill (`DEFAULT_MIN_SKILL_CORRECTIONS = 2`, `dummyindex/context/domains/memory/miner/enums.py:33`);
- at most 8 skills and 1600 characters reach the prompt;
- at most 64 entries and 32 KiB live in the cache (`dummyindex/context/domains/memory/miner/feedback.py:17-20`).

A directive in the current prompt outranks all history. Same-turn feedback therefore survives the cap before it is durable (`dummyindex/context/domains/memory/miner/feedback.py:228-237`). A revocation in the current prompt suppresses that skill's cached line at once (`dummyindex/context/domains/memory/miner/feedback.py:211-226`). The rendered text is fixed policy prose keyed by slug, never quoted transcript content (`dummyindex/context/domains/memory/miner/feedback.py:26-38`).

Privacy is structural, not incidental. No prompt text outlives parsing. `SkillDirectiveEvent` carries a sha256 `event_key`, not the text (`dummyindex/context/domains/memory/miner/models.py:60-73`, `stable_event_key` at `dummyindex/context/domains/memory/miner/corrections.py:191-209`). The cache sits under gitignored `.context/cache/` (`.gitignore:19`). The reader is fail-closed. A wrong schema version, symlink, non-regular file, oversized payload, duplicate slug, or out-of-order list all return `()` (`dummyindex/context/domains/memory/miner/feedback.py:137-201`).

### Failure-pattern miner — present, still unwired

`mine_and_feed`, `scan_transcript_store`, and `write_report` mine repeated tool-call signatures into `.context/session-memory/failure-patterns.md` (`dummyindex/context/domains/memory/miner/pipeline.py:35-97`, `dummyindex/context/domains/memory/miner/render.py:29-73`). No CLI verb, hook, or non-test module calls them. `memory mine` calls `refresh_skill_feedback`, not `mine_and_feed` (`dummyindex/context/cli/memory.py:83-85`). The memory domain re-exports only the four skill-feedback symbols (`dummyindex/context/domains/memory/__init__.py:18-23`).

Nothing reads `failure-patterns.md`. `render_session_start` surfaces NOW/RECENT/CORE only. `roll_tiers` touches NOW/RECENT/ARCHIVE. `ensure_memory_store` iterates `MemoryTier`, and this filename is deliberately not a member (`dummyindex/context/domains/memory/miner/render.py:3-7`).

## Contracts

### Tier store

- `memory_dir(context_dir: Path) -> Path` (`dummyindex/context/domains/memory/store.py:12-14`)
- `ensure_memory_store(context_dir: Path) -> tuple[str, ...]` (`dummyindex/context/domains/memory/store.py:17-32`)
- `roll_tiers(context_dir: Path, *, today: date | None = None, recent_keep_days: int = 7) -> RollReport` (`dummyindex/context/domains/memory/roll.py:45-120`)
- `render_session_start(root: Path, *, max_chars: int = 4000) -> str | None` (`dummyindex/context/domains/memory/emit.py:33-61`)
- `run_breadcrumb(*, root: Path, main_transcript: Path | None, now: datetime) -> bool` (`dummyindex/context/domains/memory/breadcrumb.py:123-135`)
- `build_breadcrumb_facts(root: Path, main_transcript: Path | None) -> BreadcrumbFacts` (`dummyindex/context/domains/memory/breadcrumb.py:102-120`)
- `write_breadcrumb(context_dir: Path, facts: BreadcrumbFacts, now: datetime) -> None` (`dummyindex/context/domains/memory/breadcrumb.py:47-59`)
- `decide_nudge(*, root: Path, main_transcript: Path | None, session_id: str, now: datetime) -> str | None` (`dummyindex/context/domains/memory/nudge.py:108-139`)
- `is_significant(output_tokens: int, subagent_file_count: int) -> bool` (`dummyindex/context/domains/memory/nudge.py:30-34`)
- `remember_plugin_present(root: Path) -> bool` (`dummyindex/context/domains/memory/detect.py:8-15`)
- `split_sections(text: str) -> tuple[str, tuple[Section, ...]]` / `section_date(heading: str) -> str | None` / `render(preamble: str, sections: tuple[Section, ...]) -> str` (`dummyindex/context/domains/memory/parse.py:24-70`)

### Transcript reader

- `resolve_session_id() -> str | None` (`dummyindex/context/domains/memory/transcript.py:43-45`)
- `find_main_transcript(*, session_id: str | None, cwd: Path) -> Path | None` (`dummyindex/context/domains/memory/transcript.py:58-76`)
- `read_session_signal(main_transcript: Path) -> SessionSignal` (`dummyindex/context/domains/memory/transcript.py:123-161`)

### Drift & gate

- `compute_drift(project_root: Path) -> DriftReport` (`dummyindex/context/drift.py:112-239`; internals `_read_doc_basis` `:449-479`, `_drop_acked_rows` `:482-511`, `_content_unchanged` `:514-526`, `_manifest_shas` `:433-446`, `_docs_fresh_mtime` `:395-404`)
- `render_drift_summary(report: DriftReport) -> str` (`dummyindex/context/drift.py:242-284`; mtime section renderer `_render_mtime_section` `:301-339`)
- `compute_badge(report: DriftReport) -> str` — labeled split `[ctx: E edited · A anchored]` (`dummyindex/context/drift.py:82-109`)
- `read_acks(context_dir) -> list[dict]` / `append_ack(...) -> dict` / `clear_acks(context_dir) -> int` / `drop_feature_acks(context_dir, feature_id) -> int` / `acks_path(context_dir) -> Path` (`dummyindex/context/domains/drift_acks.py:28-110`)
- `verify_feature(context_dir, root, feature_id) -> VerifyResult` — records one feature's committed `basis.json`. `stamp_reconciled(context_dir, root, *, force=False, to_commit=None)` only advances the anchor. Both hold `context_write_lock` (`dummyindex/context/build/reconcile.py:421-488`, `dummyindex/context/build/reconcile.py:541-595`)
- `decide_block(*, root, main_transcript, stop_hook_active, session_id="") -> str | None` (`dummyindex/context/reconcile_gate.py:289-370`)
- `render_block(report: DriftReport) -> str` (`dummyindex/context/reconcile_gate.py:74-120`) / `render_multi_block(stale, *, base) -> str` (`dummyindex/context/reconcile_gate.py:160-183`). Both name `reconcile-stamp --feature` (`tests/context/test_reconcile_gate_wording.py:29-37`)
- `discover_context_roots(root: Path) -> tuple[Path, ...]` (`dummyindex/context/reconcile_gate.py:48-64`)
- `auto_council_enabled(root: Path) -> bool` (`dummyindex/context/reconcile_gate.py:32-45`)

### Miner — skill feedback

- `refresh_skill_feedback(context_dir: Path, *, config_override: Path | None = None) -> tuple[RecurringSkillCorrection, ...]` (`dummyindex/context/domains/memory/miner/pipeline.py:128-140`)
- `scan_skill_feedback(repo_root: Path, *, config_dirs: tuple[Path, ...]) -> tuple[RecurringSkillCorrection, ...]` (`dummyindex/context/domains/memory/miner/pipeline.py:100-125`)
- `parse_skill_directive_events(path: Path, *, repo_root: Path, fallback_prefix: tuple[int, ...]) -> tuple[SkillDirectiveEvent, ...]` (`dummyindex/context/domains/memory/miner/scan.py:244-279`)
- `extract_skill_directives(text: str) -> tuple[SkillDirective, ...]` (`dummyindex/context/domains/memory/miner/corrections.py:132-188`)
- `directive_events(text, *, event_uuid, timestamp, session_id, occurred_at, fallback_order) -> tuple[SkillDirectiveEvent, ...]` (`dummyindex/context/domains/memory/miner/corrections.py:212-238`)
- `stable_event_key(*, event_uuid: str | None, timestamp: str, session_id: str, text: str) -> str` (`dummyindex/context/domains/memory/miner/corrections.py:191-209`)
- `aggregate_skill_corrections(events, *, min_corrections: int = 2) -> tuple[RecurringSkillCorrection, ...]` — raises `ValueError` when `min_corrections < 1` (`dummyindex/context/domains/memory/miner/corrections.py:251-293`)
- `normalize_skill_slug(raw: str) -> str | None` (`dummyindex/context/domains/memory/miner/corrections.py:115-123`)
- `write_skill_feedback(context_dir: Path, feedback) -> bool` (`dummyindex/context/domains/memory/miner/feedback.py:102-134`)
- `read_skill_feedback(context_dir: Path) -> tuple[RecurringSkillCorrection, ...]` (`dummyindex/context/domains/memory/miner/feedback.py:137-201`)
- `render_skill_feedback(cached, *, current: Iterable[SkillDirective] = ()) -> str` (`dummyindex/context/domains/memory/miner/feedback.py:204-248`)
- `skill_feedback_cache_path(context_dir: Path) -> Path` (`dummyindex/context/domains/memory/miner/feedback.py:41-43`)
- `resolve_claude_config_dir(*, override=None) -> Path` / `resolve_claude_config_dirs(*, override=None) -> tuple[Path, ...]` / `resolve_transcript_store(*, override=None) -> Path` (`dummyindex/context/domains/memory/miner/resolve.py:18-60`)

### Miner — failure patterns (no non-test caller)

- `scan_transcript_store(store_dir, *, repo_root=None, min_occurrences=3) -> MinerReport` and `mine_and_feed(context_dir, *, store_override=None, min_occurrences=3, all_projects=False) -> MinerReport` (`dummyindex/context/domains/memory/miner/pipeline.py:35-97`)
- `parse_transcript`, `canonical_signature`, `detect_repeated_signatures`, `render_report`, `write_report`, `project_dir_name`, and `sanitize_signature` (`dummyindex/context/domains/memory/miner/scan.py:124-172`, `dummyindex/context/domains/memory/miner/signatures.py:47-134`, `dummyindex/context/domains/memory/miner/render.py:29-73`, `dummyindex/context/domains/memory/miner/scope.py:28-73`)

### Shared I/O

- `write_text_atomic(path: Path, text: str) -> None` — byte-faithful by contract (`dummyindex/context/shared/atomic_io.py:120-129`)
- `normalize_eof_newline(path: Path) -> bool` (`dummyindex/context/shared/atomic_io.py:149-165`)
- `context_write_lock(context_dir, *, timeout=30.0, stale_after=600.0)` serialises multi-step `.context/` writes across processes with `cache/.write.lock`. It raises `TimeoutError` when busy. (`dummyindex/context/shared/atomic_io.py:18-63`, `tests/context/shared/test_atomic_io_lock.py:32-66`)
- `replace_bytes(path, data)`, `is_link(path)`, `write_text_unless_stamp_only(path, text, stamp)` (`dummyindex/context/shared/atomic_io.py:66-146`)

### CLI helpers

- `read_hook_stdin() -> dict[str, object]` — `{}` at a TTY or on malformed JSON (`dummyindex/context/cli/memory.py:20-36`)
- `resolve_transcript(hook: dict[str, object], root: Path) -> tuple[str, Path | None]` (`dummyindex/context/cli/memory.py:39-50`)

### Frozen carriers

`Section(heading, body)`, `RollReport(now_to_recent, recent_to_archive, moved_dates)`, `BreadcrumbFacts(branch, files_changed, insertions, deletions, changed_files, main_turns, subagents)` (`dummyindex/context/domains/memory/models.py:8-34`);
`SessionSignal(output_tokens, subagent_file_count, main_turns, edited_paths=(), subagent_edit_count=0)` (`dummyindex/context/domains/memory/transcript.py:25-40`);
`DriftRow(rel_path, feature_id)`, `DriftReport(rows, unassigned_new_files=(), awaiting_enrichment=(), drifted_features=(), suppressed_count=0, acked_count=0, unreadable_feature_records=())` (`dummyindex/context/drift.py:38-62`);
`ToolCallRecord(tool_name, signature, is_error, output_bytes)`, `RepeatedSignature(tool_name, signature, kind, occurrences, estimated_wasted_tokens)`, `MinerReport(signatures=(), scanned_sessions=0, unreadable_sessions=0)`, `SkillDirective(skill, kind)`, `SkillDirectiveEvent(skill, kind, event_key, session_id, occurred_at, fallback_order)`, `RecurringSkillCorrection(skill, corrections, sessions)` (`dummyindex/context/domains/memory/miner/models.py:11-82`).
Enums: `MemoryTier`, `MemoryVerb`, `AUTO_BREADCRUMB_TAG`, `TIER_HEADINGS` (`dummyindex/context/domains/memory/enums.py:8-39`); `LoopKind`, `SkillDirectiveKind` (`dummyindex/context/domains/memory/miner/enums.py:8-24`).

## On-disk formats

`.context/cache/skill-feedback.json` — `{"schema_version": 1, "skills": [{"skill", "corrections", "sessions"}]}`. Keys are exact. The list is sorted by `(-corrections, skill)`. Any deviation is rejected wholesale (`dummyindex/context/domains/memory/miner/feedback.py:84-99,156-201`).

`.context/cache/nudge-state.json` — `{session_id: {"nudged_at": iso}}`, pruned to 100 (`dummyindex/context/domains/memory/nudge.py:42-72`). `.context/cache/reconcile-gate-state.json` — same shape (`dummyindex/context/reconcile_gate.py:186-226`). `.context/features/<id>/basis.json` — committed v2 basis `{basis_version, feature_id, files, docs, verified_commit}` written only by `reconcile-stamp --feature` (`dummyindex/context/build/doc_basis.py:52-97`). `.context/cache/doc-basis.json` — legacy `{"basis_version": 1, "features": {<fid>: {<rel_path>: <blob_sha>}}}`, now read only. A wrong `basis_version` turns that tier off (`dummyindex/context/build/reconcile.py:702-703`, `dummyindex/context/drift.py:449-479`).

`.context/drift-acks.json` — committed `{"schema_version": 1, "acks": [{feature_id, path?, acked_sha, reason?, ts}]}`. It is append-only. A missing or malformed file reads back as `[]` (`dummyindex/context/domains/drift_acks.py:20-23`, `dummyindex/context/domains/drift_acks.py:33-59`, `dummyindex/context/domains/drift_acks.py:113-117`).

## Examples

**Happy path: a repeated correction becomes a standing instruction.**

1. On 2026-08-04 the user types `you keep forgetting to use the i-have-adhd skill`. The row lands in `~/.claude/projects/-mnt-…-dummyindex/<session>.jsonl` as `type: "user"`, `userType: "external"`, with this repo's `cwd`.
2. On 2026-08-06 SessionStart runs `dummyindex context memory mine --root "$CLAUDE_PROJECT_DIR"` (`dummyindex/context/hooks.py:174-185`). That calls `refresh_skill_feedback(root/".context")` (`dummyindex/context/cli/memory.py:83-85`).
3. `scan_skill_feedback` resolves every local profile (`dummyindex/context/domains/memory/miner/resolve.py:27-49`) and this repo's transcript directory name (`dummyindex/context/domains/memory/miner/scope.py:28-40`). It reads only root-level `*.jsonl` files there (`dummyindex/context/domains/memory/miner/pipeline.py:100-125`). `_iter_skill_json_lines` rejects rows without `"type":"user"` and a skill marker before any `json.loads` (`dummyindex/context/domains/memory/miner/scan.py:97-121`).
4. The surviving prompt matches a positive pattern (`dummyindex/context/domains/memory/miner/corrections.py:35-82`). `normalize_skill_slug` folds `i-have-adhd` through the alias set (`dummyindex/context/domains/memory/miner/corrections.py:111-123`). `directive_events` attaches a sha256 `event_key` and drops the text (`dummyindex/context/domains/memory/miner/corrections.py:191-238`).
5. This event plus one earlier event, with no later revocation, makes `aggregate_skill_corrections` emit `RecurringSkillCorrection(skill="i-have-adhd", corrections=2, sessions=2)` (`dummyindex/context/domains/memory/miner/corrections.py:251-293`).
6. `write_skill_feedback` rewrites `.context/cache/skill-feedback.json` atomically, only if changed (`dummyindex/context/domains/memory/miner/feedback.py:102-134`, `dummyindex/context/shared/atomic_io.py:120-129`). Hook stdout goes to `/dev/null`, so the user sees nothing.
7. The next prompt runs `memory prompt-context`. `read_skill_feedback` validates the cache fail-closed. `render_skill_feedback` emits the header and the ADHD rule (`dummyindex/context/domains/memory/miner/feedback.py:26-34`, `dummyindex/context/domains/memory/miner/feedback.py:204-248`). The CLI prints the `UserPromptSubmit` `additionalContext` payload with `suppressOutput: true` (`dummyindex/context/cli/memory.py:107-119`).
8. A prompt that says `normal mode` makes the current directive a `REVOCATION`. The cached line drops from that turn's render (`dummyindex/context/domains/memory/miner/feedback.py:211-226`).

**Other traces.**

- After editing `drift.py` without touching `features/session-memory/`, `plan-update` prints the `### Edited since docs` header and `- **session-memory** — dummyindex/context/drift.py` (`dummyindex/context/drift.py:301-339`). `plan-update --json` prints `{"edited": ["dummyindex/context/drift.py"], "anchored": {…}, "suppressed": 0, "acked": 0}` (`dummyindex/context/cli/plan_update.py:77-88`).
- Checkout noise is counted in `suppressed_count`, because its bytes match the verified basis. It renders only as `_1 mtime-touched file matched their doc-basis and were suppressed._` (`dummyindex/context/drift.py:329-334`).
