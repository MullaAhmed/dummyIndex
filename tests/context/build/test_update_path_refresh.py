"""Lane C T5: the non-destructive refresh rewrites template docs and holds failed baselines."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build import enriched_refresh
from dummyindex.context.build.enriched_refresh import refresh_deterministic_artifacts
from dummyindex.context.build.runner import build_all
from dummyindex.context.domains.features.render import _how_to_navigate_md
from dummyindex.context.output.instructions import (
    generate_how_to_use_md,
    generate_playbook_md,
)

pytestmark = pytest.mark.integration

_LEDGER = "playbooks/ownership.json"


def _tiny_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/main.py").write_text("def old():\n    return 1\n", encoding="utf-8")
    build_all(root)
    return root


def _set_stamp(root: Path, version: str) -> None:
    path = root / ".context/meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    meta["dummyindex_version"] = version
    path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def _set_template_hash(root: Path, value: str) -> None:
    path = root / ".context" / _LEDGER
    data = json.loads(path.read_text(encoding="utf-8"))
    data["playbooks"]["add-feature"]["template"] = value
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def test_legacy_templates_are_rewritten(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    ctx = root / ".context"
    (ctx / "HOW_TO_USE.md").write_text("old\n", encoding="utf-8")
    (ctx / "playbooks/add-feature.md").write_text("old\n", encoding="utf-8")
    (ctx / _LEDGER).unlink(missing_ok=True)
    (ctx / "features").mkdir(exist_ok=True)
    (ctx / "features/HOW_TO_NAVIGATE.md").write_text("old\n", encoding="utf-8")

    result = refresh_deterministic_artifacts(root)

    assert (ctx / "HOW_TO_USE.md").read_text(
        encoding="utf-8"
    ) == generate_how_to_use_md()
    assert (ctx / "playbooks/add-feature.md").read_text(
        encoding="utf-8"
    ) == generate_playbook_md("add-feature")
    assert (ctx / "features/HOW_TO_NAVIGATE.md").read_text(
        encoding="utf-8"
    ) == _how_to_navigate_md()
    assert (ctx / _LEDGER).exists()
    assert "HOW_TO_USE.md" in result.written


def test_curated_bytes_are_untouched(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    ctx = root / ".context"
    (ctx / "features/curated").mkdir(parents=True, exist_ok=True)
    # INDEX.json is derived from feature.json now (X4), so only curated docs are pinned.
    spec = ctx / "features/curated/spec.md"
    spec.write_text("# curated\nsentinel\n", encoding="utf-8")
    before = spec.read_bytes()

    refresh_deterministic_artifacts(root)

    assert spec.read_bytes() == before


def test_edited_playbook_is_reported_for_rewrite(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    ctx = root / ".context"
    refresh_deterministic_artifacts(root)
    (ctx / "playbooks/add-feature.md").write_text("mine\n", encoding="utf-8")
    _set_template_hash(root, "sha256:old")

    result = refresh_deterministic_artifacts(root)

    assert any(
        note.startswith("playbooks/add-feature.md") for note in result.needs_rewrite
    )
    assert (ctx / "playbooks/add-feature.md").read_text(encoding="utf-8") == "mine\n"


def test_failed_graph_holds_back_files_map(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _tiny_repo(tmp_path)
    files_map = root / ".context/map/files.json"
    (root / "src/main.py").write_text("def new():\n    return 2\n", encoding="utf-8")
    before = files_map.read_bytes()

    def boom(*_args, **_kwargs):
        raise RuntimeError("graph boom")

    monkeypatch.setattr(enriched_refresh, "build_graph", boom)
    result = refresh_deterministic_artifacts(root)

    assert files_map.read_bytes() == before
    assert result.failed
    assert "map/files.json" not in result.written


def test_older_cli_does_not_overwrite_newer_guide(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    ctx = root / ".context"
    _set_stamp(root, "9.9.9")
    (ctx / "HOW_TO_USE.md").write_text("newer guide\n", encoding="utf-8")

    refresh_deterministic_artifacts(root, dummyindex_version="0.1.0")

    assert (ctx / "HOW_TO_USE.md").read_text(encoding="utf-8") == "newer guide\n"
