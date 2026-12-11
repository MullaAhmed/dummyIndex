# Per-feature committed verification basis: content hashes of owned files and docs.
"""Per-feature doc basis (``features/<dir>/basis.json``, version 2).

A basis records the LF-normalized git blob sha of each owned file and feature doc
at the last ``reconcile-stamp --feature`` verification. The file is committed, so
every clone sees the same drift. Hashing ignores CRLF so Windows and Linux checkouts
agree.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from dummyindex.context.shared.atomic_io import write_text_atomic

BASIS_FILE = "basis.json"
BASIS_VERSION = 2

FEATURE_DOC_NAMES: tuple[str, ...] = (
    "spec.md",
    "plan.md",
    "concerns.md",
    "architecture.md",
    "data-model.md",
    "implementation.md",
    "product.md",
    "security.md",
    "supporting.md",
)
CORE_DOC_NAMES: tuple[str, ...] = ("spec.md", "plan.md", "concerns.md")


def blob_sha(data: bytes) -> str:
    """The git blob sha of ``data`` — no subprocess.

    Pure-python re-implementation of ``git hash-object --no-filters``:
    ``sha1(b"blob <size>\\0" + data)``.
    """
    return hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()


def basis_sha(data: bytes) -> str:
    """Blob sha after CRLF → LF, so a Windows worktree matches a Linux commit."""
    return blob_sha(data.replace(b"\r\n", b"\n"))


@dataclass(frozen=True)
class FeatureBasis:
    """Verified content of one feature: owned files and docs at a commit."""

    feature_id: str
    files: dict[str, str] = field(default_factory=dict)
    docs: dict[str, str] = field(default_factory=dict)
    verified_commit: str | None = None


def _is_str_map(value: object) -> bool:
    return isinstance(value, dict) and all(
        isinstance(k, str) and isinstance(v, str) for k, v in value.items()
    )


def read_basis(feature_dir: Path) -> FeatureBasis | None:
    """The feature's basis, or ``None`` when absent or malformed. Never raises."""
    path = feature_dir / BASIS_FILE
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(obj, dict) or obj.get("basis_version") != BASIS_VERSION:
        return None
    feature_id = obj.get("feature_id")
    verified = obj.get("verified_commit")
    if not isinstance(feature_id, str) or not feature_id:
        return None
    if verified is not None and not isinstance(verified, str):
        return None
    if not _is_str_map(obj.get("files")) or not _is_str_map(obj.get("docs")):
        return None
    return FeatureBasis(feature_id, dict(obj["files"]), dict(obj["docs"]), verified)


def write_basis(feature_dir: Path, basis: FeatureBasis) -> None:
    """Write ``basis.json`` atomically. Raises ``OSError`` on failure."""
    payload = {
        "basis_version": BASIS_VERSION,
        "feature_id": basis.feature_id,
        "verified_commit": basis.verified_commit,
        "docs": basis.docs,
        "files": basis.files,
    }
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    write_text_atomic(feature_dir / BASIS_FILE, text)


def snapshot_files(root: Path, rels: Iterable[str]) -> dict[str, str]:
    """``basis_sha`` of each readable file under ``root``; others are left out."""
    base = root.resolve()
    out: dict[str, str] = {}
    for rel in rels:
        fp = (root / rel).resolve()
        try:
            fp.relative_to(base)
            data = fp.read_bytes()
        except (ValueError, OSError):
            continue
        out[rel] = basis_sha(data)
    return dict(sorted(out.items()))


def snapshot_docs(feature_dir: Path) -> dict[str, str]:
    """``basis_sha`` of each existing feature doc and each ``flows/*.md``."""
    out: dict[str, str] = {}
    candidates = [feature_dir / name for name in FEATURE_DOC_NAMES]
    flows = feature_dir / "flows"
    if flows.is_dir():
        candidates += [
            p for p in sorted(flows.glob("*.md")) if p.is_file()
        ]
    for fp in candidates:
        try:
            if fp.is_file():
                key = fp.relative_to(feature_dir).as_posix()
                out[key] = basis_sha(fp.read_bytes())
        except OSError:
            continue
    return out


def drifted_paths(
    basis: FeatureBasis,
    current: dict[str, str],
    acked: Callable[[str], bool] | None = None,
    owned: Iterable[str] | None = None,
) -> tuple[str, ...]:
    """Sorted paths whose hash differs from ``basis``, or that were added or removed.

    ``owned`` limits the check to files the feature still owns, so a file dropped
    from ``feature.json`` stops counting. A path where ``acked(path)`` is true is
    not drift, also when the file is gone (a deleted-file ack).
    """
    scope = None if owned is None else set(owned)
    paths = set(basis.files) | set(current)
    if scope is not None:
        paths &= scope
    out = []
    for rel in paths:
        if basis.files.get(rel) == current.get(rel):
            continue
        if acked is not None and acked(rel):
            continue
        out.append(rel)
    return tuple(sorted(out))
