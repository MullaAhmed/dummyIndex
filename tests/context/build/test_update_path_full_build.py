"""Lane C T6: the full build writes template docs through the shared writer."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build.runner import build_all
from dummyindex.context.output.instructions import PLAYBOOK_IDS

pytestmark = pytest.mark.integration


def _tiny_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/main.py").write_text("def old():\n    return 1\n", encoding="utf-8")
    return root


def test_full_build_records_ownership_for_every_playbook(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)

    result = build_all(root)

    ledger = json.loads(
        (root / ".context/playbooks/ownership.json").read_text(encoding="utf-8")
    )
    assert set(ledger["playbooks"]) == set(PLAYBOOK_IDS)
    assert "playbooks/ownership.json" in result.written
    assert "HOW_TO_USE.md" in result.written


def test_full_build_keeps_edited_playbook(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    build_all(root)
    ctx = root / ".context"
    (ctx / "playbooks/fix-bug.md").write_text("mine\n", encoding="utf-8")
    path = ctx / "playbooks/ownership.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["playbooks"]["fix-bug"]["template"] = "sha256:old"
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    build_all(root)

    assert (ctx / "playbooks/fix-bug.md").read_text(encoding="utf-8") == "mine\n"
