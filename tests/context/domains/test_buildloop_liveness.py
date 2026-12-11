"""GC liveness ignores deferred items; ``mark_in_progress`` records the first tick."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.domains.gc.liveness import _liveness_block
from dummyindex.context.domains.proposals.store import mark_in_progress


def _proposal(tmp_path: Path, status: str, checklist: str) -> Path:
    target = tmp_path / ".context" / "proposals" / "work"
    target.mkdir(parents=True)
    (target / "proposal.json").write_text(
        json.dumps({"slug": "work", "status": status}), encoding="utf-8"
    )
    (target / "checklist.md").write_text(checklist, encoding="utf-8")
    return target


@pytest.mark.unit
def test_planned_proposal_with_only_deferred_items_is_not_in_flight(tmp_path):
    target = _proposal(
        tmp_path,
        "planned",
        "- [x] A\n- [ ] B <!-- deferred: needs prod key -->\n",
    )
    assert _liveness_block(target) is None


@pytest.mark.unit
def test_planned_proposal_with_open_auto_item_is_in_flight(tmp_path):
    target = _proposal(tmp_path, "planned", "- [x] A\n- [ ] B\n")
    assert _liveness_block(target) == "in-flight (checklist partial)"


@pytest.mark.unit
def test_in_progress_status_with_open_item_still_blocks(tmp_path):
    target = _proposal(tmp_path, "in_progress", "- [x] A\n- [ ] B\n")
    assert _liveness_block(target) == "in-flight (status in_progress)"


@pytest.mark.unit
def test_mark_in_progress_moves_planned_and_keeps_routing(tmp_path):
    context = tmp_path / ".context"
    target = _proposal(tmp_path, "planned", "- [x] A\n")
    payload = json.loads((target / "proposal.json").read_text(encoding="utf-8"))
    payload["routing"] = {"implementer": "haiku"}
    (target / "proposal.json").write_text(json.dumps(payload), encoding="utf-8")

    assert mark_in_progress(context, "work") is True

    after = json.loads((target / "proposal.json").read_text(encoding="utf-8"))
    assert after["status"] == "in_progress"
    assert after["routing"] == {"implementer": "haiku"}


@pytest.mark.unit
def test_mark_in_progress_sets_missing_status(tmp_path):
    context = tmp_path / ".context"
    target = tmp_path / ".context" / "proposals" / "work"
    target.mkdir(parents=True)
    (target / "proposal.json").write_text(json.dumps({"slug": "work"}), encoding="utf-8")

    assert mark_in_progress(context, "work") is True
    assert json.loads((target / "proposal.json").read_text())["status"] == "in_progress"


@pytest.mark.unit
def test_mark_in_progress_never_overwrites_done(tmp_path):
    context = tmp_path / ".context"
    target = _proposal(tmp_path, "done", "- [x] A\n")

    assert mark_in_progress(context, "work") is False
    assert json.loads((target / "proposal.json").read_text())["status"] == "done"


@pytest.mark.unit
def test_mark_in_progress_tolerates_absent_or_corrupt_file(tmp_path):
    context = tmp_path / ".context"
    assert mark_in_progress(context, "work") is False

    target = tmp_path / ".context" / "proposals" / "work"
    target.mkdir(parents=True)
    (target / "proposal.json").write_text("{not json", encoding="utf-8")
    assert mark_in_progress(context, "work") is False


@pytest.mark.unit
def test_mark_in_progress_refuses_invalid_slug_without_raising(tmp_path):
    assert mark_in_progress(tmp_path / ".context", "../x") is False
