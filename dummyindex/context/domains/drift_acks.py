"""Ack store — user-recorded dismissals for drift rows (``drift-ack`` verb).

An ack records "feature ``X``'s file ``Y`` at sha ``Z`` is known-good" as an
append-only ``{feature_id, path?, acked_sha, reason?, ts}`` entry in committed
``.context/drift-acks.json``. ``context/drift.py`` suppresses a row only while the
file's sha equals ``acked_sha``, so any edit auto-expires it. The legacy
``cache/drift-acks.json`` is read only while the new file is absent. Reads never
raise; writes are atomic (tmp + replace). No function here takes the write lock;
callers hold ``context_write_lock``.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from dummyindex.context.shared.atomic_io import write_text_atomic

# Committed, so a fresh clone sees the same acknowledged drift.
ACKS_REL = Path("drift-acks.json")
LEGACY_ACKS_REL = Path("cache") / "drift-acks.json"
ACKS_SCHEMA_VERSION = 1
# Ack sha for an owned file that is deleted. A deleted file has no bytes to hash.
DELETED_ACK_SHA = "deleted"


def acks_path(context_dir: Path) -> Path:
    """Path to the committed ack store (``.context/drift-acks.json``)."""
    return context_dir / ACKS_REL


def read_acks(context_dir: Path) -> list[dict]:
    """Every recorded ack entry, oldest first; ``[]`` when none/unreadable.

    The legacy cache file is read only when the committed file is absent.
    """
    path = acks_path(context_dir)
    if not path.exists():
        path = context_dir / LEGACY_ACKS_REL
    return _load(path)


def _load(path: Path) -> list[dict]:
    """Corrupt-tolerant read: a missing file, bad JSON, a non-dict payload or a
    non-list ``acks`` key all give ``[]``. Non-dict entries are dropped so
    consumers can index fields safely."""
    if not path.exists():
        return []
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError, OSError):
        return []
    if not isinstance(obj, dict):
        return []
    raw = obj.get("acks")
    if not isinstance(raw, list):
        return []
    return [entry for entry in raw if isinstance(entry, dict)]


def append_ack(
    context_dir: Path,
    *,
    feature_id: str,
    acked_sha: str,
    path: str | None = None,
    reason: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Append one ack entry atomically and return it.

    Append-only: an existing entry is never rewritten, so a suppressed row keeps
    its provenance. Stale entries leave only through ``drop_feature_acks``. ``now`` is injectable for
    testability (defaults to wall-clock).
    """
    entry: dict = {
        "feature_id": feature_id,
        "path": path,
        "acked_sha": acked_sha,
        "reason": reason,
        "ts": (now or datetime.now()).isoformat(),
    }
    acks = read_acks(context_dir)
    acks.append(entry)
    _write(context_dir, acks)
    return entry


def clear_acks(context_dir: Path) -> int:
    """Drop every ack entry; returns how many were removed (idempotent).

    The store file itself stays behind (rewritten to an empty list) so the
    schema marker survives; the next append starts fresh.
    """
    acks = read_acks(context_dir)
    count = len(acks)
    if count:
        _write(context_dir, [])
    return count


def drop_feature_acks(context_dir: Path, feature_id: str) -> int:
    """Remove the acks of one feature; writes only when some were removed."""
    acks = read_acks(context_dir)
    kept = [a for a in acks if a.get("feature_id") != feature_id]
    removed = len(acks) - len(kept)
    if removed:
        _write(context_dir, kept)
    return removed


def _write(context_dir: Path, acks: list[dict]) -> None:
    payload = json.dumps(
        {"schema_version": ACKS_SCHEMA_VERSION, "acks": acks}, indent=2
    )
    write_text_atomic(acks_path(context_dir), payload + "\n")
