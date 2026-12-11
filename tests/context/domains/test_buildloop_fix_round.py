"""Verify-round fixes: in_progress settled state, gc recommendation, defer and closeout guards, GATE ruling."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.cli.build_loop import run as run_build
from dummyindex.context.domains.buildloop import BuildLoopError, parse_checklist
from dummyindex.context.domains.buildloop.checklist import defer_item
from dummyindex.context.domains.buildloop.models import ItemKind
from dummyindex.context.domains.gc.enums import CandidateKind, Recommendation
from dummyindex.context.domains.gc.liveness import _liveness_block
from dummyindex.context.domains.gc.models import Candidate
from dummyindex.context.domains.gc.recommend import recommend
from dummyindex.context.domains.gc.signals import classify
from dummyindex.context.domains.proposals import closeout_workspace
from dummyindex.context.domains.proposals.closeout import CloseoutError
from dummyindex.context.domains.proposals.retirement import (
    ADMIN_FILES,
    workspace_inventory,
)

_SLUG = "work"


def _workspace(tmp_path: Path, checklist: str, status: str) -> Path:
    target = tmp_path / ".context" / "proposals" / _SLUG
    target.mkdir(parents=True)
    (target / "checklist.md").write_text(checklist, encoding="utf-8")
    (target / "proposal.json").write_text(
        json.dumps({"slug": _SLUG, "status": status}), encoding="utf-8"
    )
    (target / "plan.md").write_text("# Plan\n", encoding="utf-8")
    (target / "spec.md").write_text("# Spec\n", encoding="utf-8")
    return target


def _recommendation(tmp_path: Path, status: str):
    context = tmp_path / ".context"
    candidate = Candidate(
        kind=CandidateKind.PROPOSAL,
        slug=_SLUG,
        rel_path=f".context/proposals/{_SLUG}",
        status=status,
    )
    candidate = Candidate(
        kind=candidate.kind,
        slug=candidate.slug,
        rel_path=candidate.rel_path,
        status=status,
        signals=classify(candidate, context, tmp_path),
    )
    return recommend(candidate, context)


# --- F1: in_progress with no open items is settled, not in flight


@pytest.mark.unit
def test_in_progress_with_only_deferred_left_stays_in_flight(tmp_path):
    # Closeout settles in_progress and carries deferred items; GC must not delete first.
    target = _workspace(
        tmp_path,
        "- [x] A\n- [ ] B <!-- deferred: needs prod key -->\n",
        "in_progress",
    )
    assert _liveness_block(target) == "in-flight (status in_progress)"


@pytest.mark.unit
def test_in_progress_with_open_item_is_in_flight(tmp_path):
    target = _workspace(tmp_path, "- [x] A\n- [ ] B\n", "in_progress")
    assert _liveness_block(target) == "in-flight (status in_progress)"


# --- F2: gc does not keep a settled in_progress proposal


@pytest.mark.unit
def test_in_progress_all_ticked_is_recommended_close(tmp_path):
    _workspace(tmp_path, "- [x] A\n- [x] B\n", "in_progress")
    assert _recommendation(tmp_path, "in_progress") == (
        Recommendation.CLOSE,
        "checklist complete",
    )


@pytest.mark.unit
def test_in_progress_only_deferred_left_is_recommended_close(tmp_path):
    _workspace(
        tmp_path,
        "- [x] A\n- [ ] B <!-- deferred: needs prod key -->\n",
        "in_progress",
    )
    assert _recommendation(tmp_path, "in_progress")[0] is Recommendation.CLOSE


@pytest.mark.unit
def test_in_progress_with_open_item_is_still_kept(tmp_path):
    _workspace(tmp_path, "- [x] A\n- [ ] B\n", "in_progress")
    assert _recommendation(tmp_path, "in_progress") == (
        Recommendation.KEEP,
        "build in progress",
    )


# --- F3: defer refuses disposable path citations


@pytest.mark.unit
def test_defer_reason_citing_proposal_path_is_refused(tmp_path):
    target = _workspace(tmp_path, "- [ ] Live step\n", "planned")
    with pytest.raises(BuildLoopError, match="disposable|proposals"):
        defer_item(target / "checklist.md", 0, "see .context/proposals/old/spec.md")
    assert parse_checklist(target / "checklist.md")[0].done is False


@pytest.mark.unit
def test_defer_item_text_citing_audit_path_is_refused(tmp_path):
    target = _workspace(
        tmp_path,
        "- [ ] Check .context/audits/old/report.md\n",
        "planned",
    )
    with pytest.raises(BuildLoopError, match="disposable|audits"):
        defer_item(target / "checklist.md", 0, "needs human")


# --- F4: closeout refuses done when nothing was built


@pytest.fixture
def closeout_ws(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        "dummyindex.context.domains.proposals.closeout.head_commit",
        lambda _root: "rev",
    )
    context = tmp_path / ".context"
    workspace = context / "proposals" / _SLUG
    workspace.mkdir(parents=True)
    (workspace / "proposal.json").write_text(
        json.dumps({"slug": _SLUG, "status": "planned"}), encoding="utf-8"
    )
    return context, workspace


def _manifest(workspace: Path) -> dict:
    inventory = workspace_inventory(workspace)
    return {
        "state": "implemented",
        "disposition": "completed",
        "source_commit": "rev",
        "reviewed_files": inventory,
        "discarded": {n: "nothing durable left" for n in inventory if n not in ADMIN_FILES},
    }


@pytest.mark.unit
def test_closeout_refuses_done_when_every_item_is_deferred(closeout_ws):
    context, workspace = closeout_ws
    (workspace / "checklist.md").write_text(
        "- [ ] A <!-- deferred: needs prod -->\n- [ ] B <!-- deferred: needs key -->\n",
        encoding="utf-8",
    )
    with pytest.raises(CloseoutError, match="nothing was built"):
        closeout_workspace(context, "proposal", _SLUG, _manifest(workspace))


# --- F5: an empty deferred marker is not a deferral


@pytest.mark.unit
def test_empty_deferred_marker_stays_open(tmp_path):
    path = tmp_path / "checklist.md"
    path.write_text("- [ ] Publish wheel <!-- deferred:  -->\n", encoding="utf-8")
    (item,) = parse_checklist(path)
    assert item.kind is ItemKind.AUTO
    assert item.defer_reason is None


# --- F6: GATE tick needs a ruling and records it


def _gate_proposal(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path
    target = root / ".context" / "proposals" / _SLUG
    target.mkdir(parents=True)
    (target / "checklist.md").write_text(
        "- [ ] **GATE** Decide X <!-- task:gate-x -->\n", encoding="utf-8"
    )
    (target / "spec.md").write_text("# Spec\n", encoding="utf-8")
    (target / "plan.md").write_text("# Plan\n", encoding="utf-8")
    return root, target


@pytest.mark.unit
def test_gate_check_without_ruling_is_refused(tmp_path, capsys):
    root, target = _gate_proposal(tmp_path)
    rc = run_build(["--proposal", _SLUG, "--root", str(root), "--check", "gate-x"])
    assert rc == 2
    assert "ruling" in capsys.readouterr().err
    assert parse_checklist(target / "checklist.md")[0].done is False


@pytest.mark.unit
def test_gate_check_with_ruling_ticks_and_records_it(tmp_path):
    root, target = _gate_proposal(tmp_path)
    rc = run_build(
        [
            "--proposal", _SLUG, "--root", str(root),
            "--check", "gate-x", "--reason", "use the v2 schema",
        ]
    )
    assert rc == 0
    assert parse_checklist(target / "checklist.md")[0].done is True
    record = json.loads((target / "checks.json").read_text(encoding="utf-8"))
    assert record["gate-x"]["gate_ruling"] == "use the v2 schema"
