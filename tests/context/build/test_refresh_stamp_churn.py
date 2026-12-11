"""A repeated `rebuild --changed` must not rewrite files for a new timestamp only."""

from __future__ import annotations

import datetime as _dt
import hashlib
import itertools
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build import meta as meta_module
from dummyindex.context.build.incremental import rebuild_changed
from dummyindex.context.build.runner import build_all
from dummyindex.context.domains.source_docs import catalog as catalog_module

pytestmark = pytest.mark.integration

_STAMPED = (
    "PROJECT.md",
    "conventions/naming.md",
    "meta.json",
    "source-docs/INDEX.json",
)


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every stamp is later than the one before it, so two runs never match by luck."""
    ticks = itertools.count()

    def _tick() -> _dt.datetime:
        start = _dt.datetime(2027, 1, 1, tzinfo=_dt.timezone.utc)
        return start + _dt.timedelta(minutes=next(ticks))

    class _Clock(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return _tick()

    monkeypatch.setattr(
        meta_module, "_now_iso", lambda: _tick().isoformat(timespec="seconds")
    )
    monkeypatch.setattr(
        catalog_module,
        "_dt",
        SimpleNamespace(datetime=_Clock, timezone=_dt.timezone),
    )


def _curated_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/main.py").write_text("def old():\n    return 1\n", encoding="utf-8")
    (root / "README.md").write_text("# Repo\n\nA tiny repo.\n", encoding="utf-8")
    build_all(root)
    feature = root / ".context/features/curated"
    feature.mkdir(parents=True)
    (feature / "feature.json").write_text(
        json.dumps({"feature_id": "curated", "name": "Curated", "files": []}),
        encoding="utf-8",
    )
    # The refresh never rewrites cache/manifest.json, and files.json tracks code
    # only. So this doc edit stays "changed" and every later run refreshes again.
    (root / "README.md").write_text("# Repo\n\nA small repo.\n", encoding="utf-8")
    return root


def _snapshot(context_dir: Path) -> dict[str, str]:
    return {
        path.relative_to(context_dir).as_posix(): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in context_dir.rglob("*")
        if path.is_file() and "cache" not in path.relative_to(context_dir).parts
    }


def _refresh(root: Path) -> None:
    result = rebuild_changed(root)
    assert result.preserved_enriched and not result.skipped


def test_second_refresh_keeps_every_byte(tmp_path: Path, clock: None) -> None:
    root = _curated_repo(tmp_path)
    _refresh(root)
    before = _snapshot(root / ".context")

    _refresh(root)

    after = _snapshot(root / ".context")
    assert sorted(k for k in before | after if before.get(k) != after.get(k)) == []


def test_real_change_moves_the_stamps(tmp_path: Path, clock: None) -> None:
    root = _curated_repo(tmp_path)
    _refresh(root)
    context_dir = root / ".context"
    before = {rel: (context_dir / rel).read_text("utf-8") for rel in _STAMPED}

    (root / "src/extra.py").write_text(
        "class Extra:\n    def run(self):\n        return 3\n", encoding="utf-8"
    )
    (root / "NOTES.md").write_text("# Notes\n\nMore.\n", encoding="utf-8")
    _refresh(root)

    meta = json.loads((context_dir / "meta.json").read_text("utf-8"))
    for rel in _STAMPED:
        assert (context_dir / rel).read_text("utf-8") != before[rel], rel
    assert meta["updated_at"] in (context_dir / "PROJECT.md").read_text("utf-8")
    assert meta["updated_at"] in (context_dir / "conventions/naming.md").read_text(
        "utf-8"
    )


def test_version_bump_alone_moves_updated_at(tmp_path: Path, clock: None) -> None:
    root = _curated_repo(tmp_path)
    rebuild_changed(root)
    meta_path = root / ".context/meta.json"
    before = json.loads(meta_path.read_text("utf-8"))

    from dummyindex.context.build.enriched_refresh import advance_version_stamp

    assert advance_version_stamp(
        root / ".context", "999.0.0", allow_downgrade=False
    )
    after = json.loads(meta_path.read_text("utf-8"))
    assert after["updated_at"] > before["updated_at"]
