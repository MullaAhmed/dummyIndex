"""Lane C fix round: full build keeps the stamp and reports template notes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build.enriched_refresh import refresh_deterministic_artifacts
from dummyindex.context.build.runner import build_all
from dummyindex.context.cli.rebuild import run

pytestmark = pytest.mark.integration

_LEDGER = ".context/playbooks/ownership.json"


def _tiny_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/main.py").write_text("def old():\n    return 1\n", encoding="utf-8")
    return root


def _set_stamp(root: Path, version: str) -> None:
    path = root / ".context/meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    meta["dummyindex_version"] = version
    path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def _stamp(root: Path) -> str:
    return json.loads((root / ".context/meta.json").read_text(encoding="utf-8"))[
        "dummyindex_version"
    ]


def _tamper_template(root: Path, playbook: str) -> None:
    path = root / _LEDGER
    data = json.loads(path.read_text(encoding="utf-8"))
    data["playbooks"][playbook]["template"] = "sha256:old"
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def test_older_cli_full_build_keeps_newer_stamp_and_guide(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    build_all(root, dummyindex_version="9.9.9")
    (root / ".context/HOW_TO_USE.md").write_text("newer guide\n", encoding="utf-8")

    build_all(root, dummyindex_version="0.38.0")

    assert _stamp(root) == "9.9.9"
    assert (root / ".context/HOW_TO_USE.md").read_text(encoding="utf-8") == "newer guide\n"


def test_full_build_reports_needs_rewrite(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    build_all(root)
    (root / ".context/playbooks/add-feature.md").write_text("mine\n", encoding="utf-8")
    _tamper_template(root, "add-feature")

    result = build_all(root)

    assert any(note.startswith("playbooks/add-feature.md") for note in result.needs_rewrite)


def test_full_build_announces_legacy_replacement(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    build_all(root)
    (root / _LEDGER).unlink()
    (root / ".context/playbooks/add-feature.md").write_text("old\n", encoding="utf-8")

    result = build_all(root)

    assert any(
        line.startswith("replaced playbooks/add-feature.md with the template")
        for line in result.replaced
    )


def test_refresh_announces_legacy_replacement(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    build_all(root)
    (root / _LEDGER).unlink()
    (root / ".context/playbooks/add-feature.md").write_text("old\n", encoding="utf-8")

    result = refresh_deterministic_artifacts(root)

    assert any(line.startswith("replaced playbooks/add-feature.md") for line in result.replaced)


def test_rebuild_cli_prints_full_build_notes(tmp_path: Path, capsys) -> None:
    root = _tiny_repo(tmp_path)
    build_all(root)
    (root / ".context/playbooks/add-feature.md").write_text("mine\n", encoding="utf-8")
    _tamper_template(root, "add-feature")
    capsys.readouterr()

    assert run([str(root)]) == 0
    assert "needs rewrite: playbooks/add-feature.md" in capsys.readouterr().out
