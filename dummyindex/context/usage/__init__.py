"""Token-usage reporting over Claude Code transcripts.

`dummyindex usage [chat|daily|session|monthly|blocks]` reads the JSONL transcripts
under `~/.claude/projects/`, deduplicates rewritten turns and renders token counts;
the single-session `chat` view powers `/tokens`, the rest aggregate every project.
Stdlib-only (bottom of the layering): imports nothing from `pipeline`, `analysis`
or `context`.
"""

from __future__ import annotations

from .aggregate import (
    by_day,
    by_model,
    by_month,
    by_session,
    chat_report,
    grand_total,
    infer_context_limit,
    into_blocks,
    sum_totals,
    window_tokens,
)
from .enums import ReportKind
from .errors import UsageError
from .models import (
    Block,
    ChatReport,
    ModelUsage,
    PeriodBucket,
    SessionBucket,
    Totals,
    TurnUsage,
)
from .report import build_report
from .transcripts import (
    default_projects_root,
    encode_project_slug,
    find_main_transcript,
    iter_all_turns,
    load_session,
    parse_timestamp,
    resolve_session_id,
    subagent_files,
)

__all__ = [
    "Block",
    "ChatReport",
    "ModelUsage",
    "PeriodBucket",
    "ReportKind",
    "SessionBucket",
    "Totals",
    "TurnUsage",
    "UsageError",
    "build_report",
    "by_day",
    "by_model",
    "by_month",
    "by_session",
    "chat_report",
    "default_projects_root",
    "encode_project_slug",
    "find_main_transcript",
    "grand_total",
    "infer_context_limit",
    "into_blocks",
    "iter_all_turns",
    "load_session",
    "parse_timestamp",
    "resolve_session_id",
    "subagent_files",
    "sum_totals",
    "window_tokens",
]
