"""Lane C T9: `rebuild --changed` says when the stamp is held and what needs a rewrite."""

from __future__ import annotations

import importlib.metadata
import json
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build.runner import build_all
from dummyindex.context.cli.rebuild import run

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


def test_held_stamp_is_announced(tmp_path: Path, capsys) -> None:
    root = _tiny_repo(tmp_path)
    _make_curated(root)
    _set_stamp(root, "0.0.1")

    assert run(["--changed", str(root)]) == 0

    out = capsys.readouterr().out
    assert "version stamp held back" in out
    assert "`dummyindex context upgrade`" in out


def test_needs_rewrite_is_announced(tmp_path: Path, capsys) -> None:
    root = _tiny_repo(tmp_path)
    _make_curated(root)
    _set_stamp(root, importlib.metadata.version("dummyindex"))
    ctx = root / ".context"
    assert run(["--changed", str(root)]) == 0
    (ctx / "playbooks/add-feature.md").write_text("mine\n", encoding="utf-8")
    ledger = ctx / "playbooks/ownership.json"
    data = json.loads(ledger.read_text(encoding="utf-8"))
    data["playbooks"]["add-feature"]["template"] = "sha256:old"
    ledger.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    capsys.readouterr()
    (root / "src/main.py").write_text("def new():\n    return 2\n", encoding="utf-8")

    assert run(["--changed", str(root)]) == 0

    assert "needs rewrite: playbooks/add-feature.md" in capsys.readouterr().out
