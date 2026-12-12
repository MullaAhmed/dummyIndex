# Usage report — spec

confidence: INFERRED

## Intent

Aggregate Claude Code token usage from JSONL transcripts under `~/.claude/projects/` into plain-text reports. The transcripts are the only source of truth. The package adds three missing things.

1. It counts each logical assistant turn **once**. Claude Code rewrites the same message across lines and across resumed or forked transcripts.
2. It folds **subagent** (`Task`) turns into their parent session.
3. It rolls the four token fields into per-chat, per-day, per-month, per-session, and per-5h-block views.

The `usage/` package is stdlib-only. It sits at the bottom of the layering table. It imports nothing from `pipeline`, `analysis`, or `context` (`dummyindex/context/usage/__init__.py:6-7`).

## User-visible behavior

Usage is `dummyindex usage [chat|daily|session|monthly|blocks]`. The kind defaults to `chat` when omitted (`dummyindex/__main__.py:56`).

- `-h`/`--help` prints the one-line usage and exits 0.
- An unknown kind exits 2 with the valid list.
- Any extra positional argument exits 2.
- A `UsageError` (missing projects dir, no usage, unidentifiable session) prints `error: <msg>` to stderr and exits 1 (`dummyindex/__main__.py:58-85`).

- `chat` (the `/tokens` slash command) is the single-session view. It prints context-window occupancy with an inferred percentage, a per-model cumulative table (deduplicated, subagents included), and a subagent note.
  The live session is identified authoritatively by `$CLAUDE_CODE_SESSION_ID`. A brand-new session whose transcript is not flushed renders as **empty**, never another session's numbers (`dummyindex/context/usage/report.py:56-77`, `dummyindex/context/usage/transcripts.py:49-70`).
- `daily` / `monthly`: per-UTC-day or per-UTC-month table, oldest first, with a `TOTAL` row (`dummyindex/context/usage/render.py:131-168`).
- `session`: one row per chat session, subagents folded in, newest first (`dummyindex/context/usage/render.py:171-186`).
- `blocks`: 5-hour billing-style windows, oldest first. The live window is marked `ACTIVE` (`dummyindex/context/usage/render.py:189-203`).

The four non-chat kinds aggregate **every** project's transcripts. They raise `UsageError` when no usage is found (`dummyindex/context/usage/report.py:36-40`).

`dummyindex sessions list --json [--root DIR] [--projects-root DIR]` lists session transcripts, newest first, as `{"sessions": [...]}`. Each item has `session_id`, `agent_id`, `agent_type`, `parent_session_id`, `cwd`, `state`, `started_at`, `last_event_at` and `warnings`. `state` is `active` when the file changed within five minutes, `finished` after an `end_turn` or `turn_duration` record, else `unknown`. Bad data gives `unknown` plus a warning, never an error. A usage error exits 2 (`dummyindex/context/cli/sessions.py:19-60`, `dummyindex/context/domains/sessions.py:40-47`, `dummyindex/context/domains/sessions.py:90-114`).

Reads are bounded: two 64 KiB windows per file, 16 MiB per session, 100 subagents and 500 main sessions (`dummyindex/context/domains/sessions.py:52-58`). The file name is the session ID. The record `cwd` is authoritative (`dummyindex/context/domains/sessions.py:148-161`). A subagent `.meta.json` sidecar sets its state (`dummyindex/context/domains/sessions.py:258-301`).

## Contracts

Public surface: `dummyindex/context/usage/__init__.py:47-76`. `list_sessions(projects_root, *, now, root=None)` reuses `parse_timestamp` and `subagent_files` (`dummyindex/context/domains/sessions.py:37`).

Orchestration (CLI entry point):
- `build_report(kind, *, projects_root, now, session_id, cwd) -> str` (`dummyindex/context/usage/report.py:19-54`). It renders the report. It raises `UsageError` when required data is absent. It has no `print`/`sys.exit`/env reads, so it is testable. The caller resolves `session_id`, `cwd`, and `projects_root` (`dummyindex/__main__.py:76-82`).

Transcript I/O (`dummyindex/context/usage/transcripts.py`, the only I/O module):
- `default_projects_root() -> Path` (`:27-31`). It returns `~/.claude/projects`, honouring `CLAUDE_CONFIG_DIR`.
- `resolve_session_id() -> Optional[str]` (`:34-37`). It reads `$CLAUDE_CODE_SESSION_ID`, else None.
- `encode_project_slug(path) -> str` (`:40-46`). Non-ASCII-alphanumeric chars become `-`.
- `find_main_transcript(projects_root, *, session_id, cwd) -> Optional[Path]` (`:49-70`). A session-id lookup is authoritative.
- `load_session(main_transcript) -> tuple[tuple[TurnUsage,...], tuple[TurnUsage,...], int]` (`:180-213`). It returns `(main_turns, subagent_turns, subagent_file_count)`, deduplicated independently.
- `iter_all_turns(projects_root, *, include_subagents=True) -> Iterator[TurnUsage]` (`:216-248`). It yields every deduplicated turn across all projects. It raises `UsageError` when the dir is absent.

Aggregation (`dummyindex/context/usage/aggregate.py`, pure):
- `sum_totals(turns) -> Totals` (`:31-44`), `grand_total(totals) -> int` (`:47-54`), `window_tokens(turn) -> int` (`:57-59`).
- `infer_context_limit(peak_window) -> int` (`:66-71`). The smallest of `CONTEXT_TIERS = (200_000, 1_000_000)` that holds the peak.
- `by_model(turns) -> tuple[ModelUsage,...]` (`:74-83`), biggest spender first.
- `chat_report(session_id, main_turns, sub_turns, *, subagent_count) -> ChatReport` (`:86-109`).
- `by_day` / `by_month` (`:127-134`), `by_session` (`:137-155`), `into_blocks(turns, *, now, window_hours=5) -> tuple[Block,...]` (`:158-202`).

Rendering (`dummyindex/context/usage/render.py`, pure str-out):
- `render_chat(report) -> str` (`:81-128`), `render_periods(buckets, *, title, key_header) -> str` (`:131-151`), `render_sessions` (`:171-186`), `render_blocks` (`:189-203`).

Data model (`dummyindex/context/usage/models.py`, all `@dataclass(frozen=True)`): `TurnUsage` (`:14-30`), `Totals` (`:33-40`), `PeriodBucket` (`:43-50`), `SessionBucket` (`:53-63`), `Block` (`:66-75`), `ModelUsage` (`:78-84`), `ChatReport` (`:87-109`).

Enums / errors: `ReportKind(str, Enum)` with `CHAT/DAILY/SESSION/MONTHLY/BLOCKS` (`dummyindex/context/usage/enums.py:13-24`). `SYNTHETIC_MODEL = "<synthetic>"` (`:29`). `UsageError(message, *, path=None)` (`dummyindex/context/usage/errors.py:10-17`).

## Examples

`dummyindex usage chat` in a live session `s1`:

1. `main` dispatches `usage` to `_run_usage` with `kind = ReportKind.CHAT` (`dummyindex/__main__.py:320-321`, `dummyindex/__main__.py:57`). It then calls `build_report` with the resolved environment (`dummyindex/__main__.py:76-82`).
2. `build_report` calls `_chat`, which globs `*/s1.jsonl`. `load_session` skips blank, non-assistant and `<synthetic>` lines and dedups the repeated `m2` turn. It returns `(main(3), sub(1), 1)` (`dummyindex/context/usage/report.py:33-34`, `dummyindex/context/usage/transcripts.py:59-65`, `dummyindex/context/usage/transcripts.py:180-213`).
3. `chat_report` computes `window_now = 2003` and infers the `200_000` limit (`dummyindex/context/usage/aggregate.py:86-109`). `render_chat` formats the table (`dummyindex/context/usage/render.py:81-128`).
4. `_run_usage` prints it and returns 0 (`dummyindex/__main__.py:86-87`). `tests/context/usage/test_report.py:22-28` asserts this.
