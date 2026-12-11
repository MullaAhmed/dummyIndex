"""Lane C T8: a stale version stamp is never moved by rebuild --changed."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build import enriched_refresh
from dummyindex.context.build.incremental import rebuild_changed
from dummyindex.context.build.runner import build_all
from dummyindex.context.output.instructions import generate_how_to_use_md

pytestmark = pytest.mark.integration


def _tiny_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/main.py").write_text("def old():\n    return 1\n", encoding="utf-8")
    build_all(root)
    return root


def _make_curated(root: Path) -> None:
    (root / ".context/features").mkdir(parents=True, exist_ok=True)
    (root / ".context/features/INDEX.json").write_text(
        '{"features": [{"feature_id": "curated", "confidence": "INFERRED"}]}\n',
        encoding="utf-8",
    )


def _set_stamp(root: Path, version: str) -> None:
    path = root / ".context/meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    meta["dummyindex_version"] = version
    path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def _stamp(root: Path) -> str:
    return json.loads((root / ".context/meta.json").read_text(encoding="utf-8"))[
        "dummyindex_version"
    ]


def test_stale_curated_index_holds_stamp_and_refreshes(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    _make_curated(root)
    _set_stamp(root, "0.1.0")
    (root / ".context/HOW_TO_USE.md").write_text("old\n", encoding="utf-8")

    result = rebuild_changed(root, dummyindex_version="9.9.9")

    assert result.skipped is False
    assert result.preserved_enriched is True
    assert result.stamp_held is True
    assert _stamp(root) == "0.1.0"
    assert (root / ".context/HOW_TO_USE.md").read_text(
        encoding="utf-8"
    ) == generate_how_to_use_md()


def test_current_index_without_edits_is_skipped(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    _make_curated(root)
    _set_stamp(root, "9.9.9")

    result = rebuild_changed(root, dummyindex_version="9.9.9")

    assert result.skipped is True


def test_stale_deterministic_index_holds_stamp_after_full_build(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    _set_stamp(root, "0.1.0")
    (root / "src/main.py").write_text("def new():\n    return 2\n", encoding="utf-8")

    result = rebuild_changed(root, dummyindex_version="9.9.9")

    assert result.build_result is not None
    assert _stamp(root) == "0.1.0"
    assert result.stamp_held is True


def test_failed_refresh_is_retried_on_next_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _tiny_repo(tmp_path)
    _make_curated(root)
    _set_stamp(root, "9.9.9")
    (root / "src/main.py").write_text("def new():\n    return 2\n", encoding="utf-8")

    def boom(*_args, **_kwargs):
        raise RuntimeError("graph boom")

    monkeypatch.setattr(enriched_refresh, "build_graph", boom)
    rebuild_changed(root, dummyindex_version="9.9.9")
    monkeypatch.undo()

    second = rebuild_changed(root, dummyindex_version="9.9.9")

    assert second.skipped is False
