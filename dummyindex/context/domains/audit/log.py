"""Debate resumption log for an audit — ``_debate-log.json``.

Ported from the council log (``context.domains.council``). Every persona
invocation in every round atomically appends a ``{timestamp, round, persona,
status, note}`` entry, so the skill can resume (skip ``complete`` rounds), re-run
only failed auditors, and show what ran. Convergence is the skill's call; the log
records work status only, and ``MAX_REBUTTAL_ROUNDS`` bounds the loop.
"""

from __future__ import annotations

import datetime as _dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dummyindex.context.shared.atomic_io import context_write_lock, write_text_atomic

from ..log_scan import last_matching
from .enums import LogStatus
from .errors import AuditLogError

LOG_SCHEMA_VERSION = 1
_DEBATE_LOG = "_debate-log.json"

_VALID_STATUSES = frozenset(s.value for s in LogStatus)


@dataclass(frozen=True)
class LogEntry:
    timestamp: str
    round: int
    persona: str
    status: str
    note: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "round": self.round,
            "persona": self.persona,
            "status": self.status,
            "note": self.note,
        }


def append_log(
    workspace: Path,
    *,
    round_num: int,
    persona: str,
    status: str,
    note: str | None = None,
    now: _dt.datetime | None = None,
) -> LogEntry:
    """Append one entry to ``<workspace>/_debate-log.json``.

    ``workspace`` is the ``.context/audits/<slug>/`` directory. Creates the log
    file if missing. Validates ``status`` against the four allowed values and
    ``round_num`` against ``[0, ...]``. Runs under ``context_write_lock``. An
    unreadable log raises ``AuditLogError`` and stays on disk untouched.
    """
    workspace = workspace.resolve()
    if not workspace.is_dir():
        raise AuditLogError(f"audit folder not found: {workspace}")
    if status not in _VALID_STATUSES:
        raise AuditLogError(
            f"status must be one of {sorted(_VALID_STATUSES)}, got {status!r}"
        )
    if not isinstance(round_num, int) or round_num < 0:
        raise AuditLogError(f"round must be a non-negative int, got {round_num!r}")
    if not persona or "/" in persona:
        raise AuditLogError(f"invalid persona name: {persona!r}")

    log_path = workspace / _DEBATE_LOG
    entry = LogEntry(
        timestamp=(now or _dt.datetime.now(_dt.timezone.utc)).isoformat(
            timespec="seconds"
        ),
        round=round_num,
        persona=persona,
        status=status,
        note=note,
    )
    try:
        with context_write_lock(workspace.parent.parent):
            payload = _load_for_append(log_path)
            payload.setdefault("schema_version", LOG_SCHEMA_VERSION)
            payload.setdefault("slug", workspace.name)
            payload.setdefault("entries", []).append(entry.to_dict())
            write_text_atomic(log_path, json.dumps(payload, indent=2) + "\n")
    except TimeoutError as exc:
        raise AuditLogError(str(exc)) from exc
    return entry


def _load_for_append(log_path: Path) -> dict[str, Any]:
    if not log_path.exists():
        return {}
    try:
        payload = json.loads(log_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AuditLogError(f"unreadable debate log {log_path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise AuditLogError(f"debate log {log_path} is not a JSON object")
    return payload


def read_log(workspace: Path) -> tuple[LogEntry, ...]:
    """Return every entry for an audit's debate log. Empty tuple if absent."""
    log_path = workspace.resolve() / _DEBATE_LOG
    if not log_path.exists():
        return ()
    try:
        payload = json.loads(log_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ()
    out: list[LogEntry] = []
    for raw in payload.get("entries", []):
        out.append(
            LogEntry(
                timestamp=raw.get("timestamp", ""),
                round=int(raw.get("round", 0)),
                persona=raw.get("persona", ""),
                status=raw.get("status", ""),
                note=raw.get("note"),
            )
        )
    return tuple(out)


def is_round_complete(workspace: Path, round_num: int) -> bool:
    """True if every persona that *started* ``round_num`` reached ``complete``
    (or ``skipped``). False if any is still ``started``/``failed``, or none ran."""
    by_persona: dict[str, str] = {}
    for entry in read_log(workspace):
        if entry.round != round_num:
            continue
        by_persona[entry.persona] = entry.status
    if not by_persona:
        return False
    return all(
        v in (LogStatus.COMPLETE.value, LogStatus.SKIPPED.value)
        for v in by_persona.values()
    )


def completed_rounds(workspace: Path) -> tuple[int, ...]:
    """Every round number that is fully complete, ascending. Drives resumption."""
    rounds = {entry.round for entry in read_log(workspace)}
    return tuple(sorted(r for r in rounds if is_round_complete(workspace, r)))


def latest_status(workspace: Path, round_num: int, persona: str) -> str | None:
    """The most recent status for one (round, persona) pair, or None."""
    return last_matching(
        read_log(workspace),
        lambda entry: entry.round == round_num and entry.persona == persona,
    )
