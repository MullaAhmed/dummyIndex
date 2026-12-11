"""`.context/meta.json` schema, I/O, and Meta dataclass.

Stable surface: `Meta`, `SCHEMA_VERSION`, `new_meta`, `read_meta`, `write_meta`.
Schema 2 marks the sharded symbol-graph format; its fields match v1, so `read_meta`
still loads v1 and refuses only a newer schema (upgrade dummyindex to read it). A
deterministic refresh moves 1 → 2 only after its required artifacts were written.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dummyindex.context.shared.atomic_io import write_text_unless_stamp_only

SCHEMA_VERSION = 2


def resolve_recorded_root(recorded: object, context_dir: Path) -> Path:
    """Resolve portable roots relative to the index, preserving legacy absolutes."""
    fallback = context_dir.parent.resolve()
    if not isinstance(recorded, str) or not recorded:
        return fallback
    path = Path(recorded)
    return path if path.is_absolute() else (fallback / path).resolve()


_UPDATED_AT = re.compile(r'(?m)^  "updated_at": "[^"]*",?$')


@dataclass(frozen=True)
class Meta:
    schema_version: int
    dummyindex_version: str
    created_at: str
    updated_at: str
    root: str
    languages: tuple[str, ...] = ()
    file_count: int = 0
    symbol_count: int = 0
    config: dict[str, Any] = field(default_factory=dict)
    indexed_commit: str | None = None  # git HEAD at index time; None off-git
    restyled_ruleset: int | None = None  # ruleset version the docs were restyled under

    def with_updates(self, **changes: Any) -> Meta:
        current = asdict(self)
        current["languages"] = tuple(current.get("languages", ()))
        current.update(changes)
        current["updated_at"] = _now_iso()
        return Meta(**current)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_meta(root: Path, dummyindex_version: str) -> Meta:
    now = _now_iso()
    return Meta(
        schema_version=SCHEMA_VERSION,
        dummyindex_version=dummyindex_version,
        created_at=now,
        updated_at=now,
        root=str(root.resolve()),
    )


def read_meta(path: Path) -> Meta:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"meta.json must be a JSON object, got {type(raw).__name__}")
    version = raw.get("schema_version")
    if not isinstance(version, int):
        raise ValueError("meta.json missing integer schema_version")
    if version > SCHEMA_VERSION:
        raise ValueError(
            f"meta.json schema_version={version} is newer than this dummyindex build "
            f"(supports up to {SCHEMA_VERSION}) — upgrade dummyindex"
        )
    for required in ("dummyindex_version", "created_at", "updated_at", "root"):
        if required not in raw:
            raise ValueError(f"meta.json missing required field '{required}'")
    return Meta(
        schema_version=version,
        dummyindex_version=str(raw["dummyindex_version"]),
        created_at=str(raw["created_at"]),
        updated_at=str(raw["updated_at"]),
        root=str(raw["root"]),
        languages=tuple(raw.get("languages", ())),
        file_count=int(raw.get("file_count", 0)),
        symbol_count=int(raw.get("symbol_count", 0)),
        config=dict(raw.get("config", {})),
        indexed_commit=_opt_str(raw.get("indexed_commit")),
        restyled_ruleset=_opt_int(raw.get("restyled_ruleset")),
    )


def _opt_str(value: Any) -> str | None:
    """Coerce a meta field to a non-empty string, else None.

    ``indexed_commit`` is optional and additive — absent or empty means
    "no anchor" (a non-git build, or an index written by a pre-0.15.2
    dummyindex). Never raises.
    """
    return value if isinstance(value, str) and value else None


def _opt_int(value: Any) -> int | None:
    """Coerce a meta field to an int, else None. Booleans are not ints here."""
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def write_meta(path: Path, meta: Meta) -> None:
    """Write ``meta``; a change of ``updated_at`` alone is not written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(meta)
    payload["languages"] = list(meta.languages)  # JSON has no tuple type
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    write_text_unless_stamp_only(path, text, _UPDATED_AT)
