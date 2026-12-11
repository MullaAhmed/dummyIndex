"""Closeout carries deferred checklist items into ``pending_verification``."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.domains.buildloop import parse_checklist
from dummyindex.context.domains.proposals import closeout_workspace, draft_manifest
from dummyindex.context.domains.proposals.closeout import CloseoutError
from dummyindex.context.domains.proposals.retirement import (
    ADMIN_FILES,
    workspace_inventory,
)


@pytest.fixture
def ws(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        "dummyindex.context.domains.proposals.closeout.head_commit",
        lambda _root: "rev",
    )
    context = tmp_path / ".context"
    workspace = context / "proposals" / "work"
    workspace.mkdir(parents=True)
    (workspace / "proposal.json").write_text(
        json.dumps({"slug": "work", "status": "planned"}), encoding="utf-8"
    )
    return context, workspace


def _manifest(workspace: Path, **extra) -> dict:
    inventory = workspace_inventory(workspace)
    return {
        "state": "implemented",
        "disposition": "completed",
        "source_commit": "rev",
        "reviewed_files": inventory,
        "discarded": {
            n: "nothing durable left" for n in inventory if n not in ADMIN_FILES
        },
        **extra,
    }


@pytest.mark.unit
def test_deferred_only_closeout_carries_rows_and_drops_lines(ws):
    context, workspace = ws
    checklist = workspace / "checklist.md"
    checklist.write_text(
        "- [x] Implement\n- [ ] Publish wheel <!-- deferred: needs registry login -->\n",
        encoding="utf-8",
    )
    item = parse_checklist(checklist)[1]

    receipt = closeout_workspace(context, "proposal", "work", _manifest(workspace))

    (row,) = receipt["pending_verification"]
    assert row["task_id"] == item.item_id
    assert row["description"] == item.text
    assert row["reason"] == "needs registry login"
    assert "Publish wheel" not in checklist.read_text(encoding="utf-8")
    status = json.loads((workspace / "proposal.json").read_text(encoding="utf-8"))
    assert status["status"] == "done"


@pytest.mark.unit
def test_deferred_item_already_named_is_not_duplicated(ws):
    context, workspace = ws
    checklist = workspace / "checklist.md"
    checklist.write_text(
        "- [x] Implement\n- [ ] Publish wheel <!-- deferred: needs registry login -->\n",
        encoding="utf-8",
    )
    item = parse_checklist(checklist)[1]
    manifest = _manifest(
        workspace,
        pending_verification=[
            {"task_id": item.item_id, "description": "Publish wheel"}
        ],
    )

    receipt = closeout_workspace(context, "proposal", "work", manifest)

    assert len(receipt["pending_verification"]) == 1


@pytest.mark.unit
def test_open_non_deferred_item_still_blocks_closeout(ws):
    context, workspace = ws
    (workspace / "checklist.md").write_text(
        "- [x] Implement\n- [ ] Still to build\n", encoding="utf-8"
    )
    with pytest.raises(CloseoutError, match="checklist is incomplete"):
        closeout_workspace(context, "proposal", "work", _manifest(workspace))


@pytest.mark.unit
def test_draft_treats_deferred_only_checklist_as_done(ws):
    context, workspace = ws
    (workspace / "checklist.md").write_text(
        "- [x] Implement\n- [ ] Publish wheel <!-- deferred: needs registry login -->\n",
        encoding="utf-8",
    )
    draft = draft_manifest(context, "proposal", "work")
    assert draft["state"] == "implemented"
    assert draft["disposition"] == "completed"
