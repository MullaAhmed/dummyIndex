# Usage report — plan

confidence: INFERRED

## Where it lives

`dummyindex/context/usage/` is a stdlib-only domain package. `transcripts.py` is the only I/O module. It locates, streams, parses and dedups.

`aggregate.py` holds pure roll-ups. `render.py` holds pure string formatting. `report.py` orchestrates. `models.py`, `enums.py` and `errors.py` hold carriers, enums and errors.

The usage caller is the CLI boundary `dummyindex/__main__.py:41-87`. `_run_usage` owns env reads, `print` and exit codes. Tests live in `tests/context/usage/`, with a `conftest.py` fixture.

**Inbound surface is two callers.** `_run_usage` invokes `build_report`. The session listing imports `parse_timestamp` and `subagent_files` from the package, and `default_projects_root` (`dummyindex/context/domains/sessions.py:37`, `dummyindex/context/cli/sessions.py:51`).

`dummyindex/context/cli/memory.py:39-50` (`resolve_transcript`) does not consume this package. It uses a sibling transcript locator in `dummyindex.context.domains.memory`. They share a concept but no code. Unifying the two locators is a cross-domain change.

## Architecture

A strict one-way pipeline. Each stage has a narrower I/O contract than the last.

1. `transcripts.py` streams a transcript line by line and never slurps the file, since files run to tens of MB. It yields deduplicated frozen `TurnUsage` records.
2. `aggregate.py` turns those records into frozen buckets: `Totals`, `PeriodBucket`, `SessionBucket`, `Block` and `ChatReport`. It is pure.
3. `render.py` turns buckets into display strings. It is pure.
4. `report.build_report` wires the three for one report kind. `_run_usage` is the only place that prints and exits.

The session listing is a second reader. `list_sessions` walks `*/*.jsonl` and builds one item per main session and per subagent (`dummyindex/context/domains/sessions.py:90-114`, `dummyindex/context/domains/sessions.py:127-229`). `_read_transcript` reads at most two windows per file (`dummyindex/context/domains/sessions.py:319-348`). `cli/sessions.py` only parses flags and prints JSON (`dummyindex/context/cli/sessions.py:19-60`). Contract fixtures live in `tests/fixtures/contract/sessions-list.json` and `tests/fixtures/sessions/`.

## Data model

Source records are JSONL lines under `~/.claude/projects/<slug>/<session>.jsonl` (main thread) and `<slug>/<session>/subagents/agent-*.jsonl` (subagents). `_read_file` takes `session_id` and `project` from the **file path**, not the line. So a subagent turn folds into its parent session (`dummyindex/context/usage/transcripts.py:180-213`, `dummyindex/context/usage/models.py:14-30`).

Parsing (`_turn_from_line`) keeps a line only when it is `type == "assistant"`. The line must carry a dict `message.usage`. It must not use the `<synthetic>` placeholder model. It needs a parseable ISO-8601 timestamp. All timestamps are coerced to tz-aware UTC.

### Dedup is the load-bearing transform

Claude Code rewrites the same message across lines and resumed or forked transcripts. The same logical turn must count **once**. The dedup key is `message.id|requestId`. It falls back to the line `uuid` without a message id (`dummyindex/context/usage/transcripts.py:90-101`).

Seen-set **scope differs by reader**. This is the subtle invariant:
- `load_session` dedups main and subagents with **independent** seen-sets, since message ids never collide across them (`dummyindex/context/usage/transcripts.py:180-213`).
- `iter_all_turns` uses **one global** seen-set across every project. A turn duplicated across resumed transcripts counts once globally (`dummyindex/context/usage/transcripts.py:216-248`).

`by_session` groups already-deduped turns by `session_id` (`dummyindex/context/usage/aggregate.py:137-155`). An unreadable file is skipped, not fatal.

### Roll-up shapes

- `window_tokens` is input plus both cache fields: context occupancy, without output. `grand_total` sums all four fields.
- `into_blocks` floors the first turn to the hour. It opens a new window when a turn lands five hours after the open time or after the previous turn. A window is active when `now` is inside it (`dummyindex/context/usage/aggregate.py:158-202`).

## Key decisions

- **Strict layering, one I/O module.** `aggregate` and `render` are pure, so the pipeline is directly testable. `build_report` runs over a synthetic dir with no env or stdout (`dummyindex/context/usage/report.py:19-54`, `.context/conventions/coding-practices.md:44`).
- **Session id is authoritative and never substitutes a sibling.** Borrowing another chat's numbers is a silent correctness bug. A known session with no flushed transcript renders empty (`dummyindex/context/usage/transcripts.py:49-70`). Tests: `tests/context/usage/test_report.py` and `tests/context/usage/test_transcripts.py`.
- **Infer the context limit.** The transcript never records the model window. `infer_context_limit` picks the smallest `CONTEXT_TIERS` value that holds the peak window (`dummyindex/context/usage/aggregate.py:66-71`).
- **Frozen dataclasses throughout.** The data-only carrier convention requires them (`.context/conventions/coding-practices.md:8-11`). `ReportKind(str, Enum)` round-trips through CLI args and stays Python 3.10 safe (`dummyindex/context/usage/enums.py:13-24`).
- **Best-effort reads over hard failure.** One bad line should not sink a read-mostly summary (`dummyindex/context/usage/transcripts.py:136-169`).
- **Env reads stay at the seam.** `CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_SESSION_ID` are read in `default_projects_root` and `resolve_session_id` (`dummyindex/context/usage/transcripts.py:27-37`).

## Open questions

- `feature.json` lists `transcripts_parse_timestamp` and `transcripts_subagent_files` as `entry_points`. Both are now public and listed in `__all__` (`dummyindex/context/usage/__init__.py:47-76`). The session listing imports them (`dummyindex/context/domains/sessions.py:37`).
- `infer_context_limit` caps at 1M. A session above 1M reports `≈>100%`, and `render.py` has no clamp.
- `find_main_transcript` without `session_id` picks the newest transcript for the cwd project (`dummyindex/context/usage/transcripts.py:66-70`). The docstring calls this a best guess flagged by the caller. `render_chat` emits no explicit marker.
