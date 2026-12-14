"""`dummyindex context gc status|delete|closeout|stamp|signal` — the wire-only GC CLI.

Drives ``dispatch(["gc", ...])`` on a synthetic ``tmp_path`` ``.context/``
(never this repo's) and pins the wiring: verbs, flags, exit codes (2 on a guard
or usage violation, else 0), the ``--json`` shape, dry-run vs ``--yes``, and the
``signal`` throttle. A real ``git init`` backs the tracked, throttle and stamp
cases; ``--root <tmp_path>`` makes ``context_dir.parent`` the repo root.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from dummyindex.context.cli import dispatch
from dummyindex.context.domains.council import append_log, is_stage_complete
from dummyindex.context.domains.proposals.retirement import workspace_inventory

_SESSION_ENV = "CLAUDE_CODE_SESSION_ID"

# A complete checklist — liveness must NOT refuse a delete of this proposal.
_CHECKLIST_DONE = (
    "# Checklist — done\n\n- [x] First item done.\n- [x] Second item done.\n"
)
# A partial checklist — liveness MUST refuse without --force-partial.
_CHECKLIST_PARTIAL = (
    "# Checklist — partial\n\n- [x] First item done.\n- [ ] Second still open.\n"
)


# --- fixture helpers


def _git(repo_root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _init_repo(tmp_path: Path) -> Path:
    """`tmp_path` as a real git repo; return its ``.context/`` dir."""
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Test")
    context_dir = tmp_path / ".context"
    (context_dir / "proposals").mkdir(parents=True)
    (context_dir / "audits").mkdir(parents=True)
    return context_dir


def _write_proposal(
    context_dir: Path,
    slug: str,
    *,
    status: str = "done",
    checklist: str = _CHECKLIST_DONE,
) -> Path:
    workspace = context_dir / "proposals" / slug
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "proposal.json").write_text(
        json.dumps({"slug": slug, "title": slug, "status": status}, indent=2) + "\n",
        encoding="utf-8",
    )
    (workspace / "checklist.md").write_text(checklist, encoding="utf-8")
    return workspace


def _write_audit(context_dir: Path, slug: str, *, report: bool = True) -> Path:
    workspace = context_dir / "audits" / slug
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "audit.json").write_text(
        json.dumps({"slug": slug}, indent=2) + "\n", encoding="utf-8"
    )
    if report:
        (workspace / "report.md").write_text("# findings\n", encoding="utf-8")
    return workspace


def _commit_all(tmp_path: Path, message: str = "fixture") -> str:
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", message)
    return _git(tmp_path, "rev-parse", "HEAD").strip()


def _fill_draft(draft: Path) -> None:
    """Give every empty discard reason in a closeout draft a value."""
    data = json.loads(draft.read_text(encoding="utf-8"))
    for key in data["discarded"]:
        data["discarded"][key] = "obsolete"
    draft.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _closed_out(
    tmp_path: Path, context_dir: Path, slug: str, *, commit: bool = True
) -> Path:
    """A closeout-receipted proposal, committed by default; return its workspace."""
    workspace = _write_proposal(context_dir, slug, status="planned")
    (workspace / "notes.md").write_text("notes\n", encoding="utf-8")
    (context_dir / "INDEX.md").write_text(
        f"- .context/proposals/{slug}/notes.md\n", encoding="utf-8"
    )
    _commit_all(tmp_path)
    assert (
        dispatch(
            [
                "gc",
                "closeout",
                "--draft",
                "--kind",
                "proposal",
                "--slug",
                slug,
                "--root",
                str(tmp_path),
            ]
        )
        == 0
    )
    draft = context_dir / "cache" / "gc" / f"closeout-proposal-{slug}.json"
    _fill_draft(draft)
    assert (
        dispatch(
            [
                "gc",
                "closeout",
                "--kind",
                "proposal",
                "--slug",
                slug,
                "--manifest",
                str(draft),
                "--root",
                str(tmp_path),
            ]
        )
        == 0
    )
    if commit:
        _commit_all(tmp_path)
    return workspace


def _orphan_anchor(tmp_path: Path) -> Path:
    """A repo whose recorded anchor is unknown to it; return ``.context/``."""
    context_dir = _init_repo(tmp_path)
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    _commit_all(tmp_path)
    state = context_dir / "gc" / "state.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        json.dumps({"anchor": "0123456789abcdef0123456789abcdef01234567"}),
        encoding="utf-8",
    )
    return context_dir


# ----- gc status ------------------------------------------------------------


@pytest.mark.integration
def test_status_human_lists_candidates_with_signals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "live-feature", status="done")
    _write_audit(context_dir, "cache-audit", report=True)
    archive = context_dir / "proposals" / "_archive" / "old-thing"
    archive.mkdir(parents=True)
    (archive / "spec.md").write_text("archived\n", encoding="utf-8")
    _commit_all(tmp_path)

    code = dispatch(["gc", "status", "--root", str(tmp_path)])
    out = capsys.readouterr().out

    assert code == 0
    assert "live-feature" in out
    assert "cache-audit" in out
    assert "report-written" in out
    assert "old-thing" in out  # the _archive child surfaces as a candidate
    assert "archived" in out  # its kind label
    assert "threshold=10" in out


@pytest.mark.integration
def test_status_json_emits_expected_shape(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "feat", status="planned", checklist=_CHECKLIST_PARTIAL)
    _commit_all(tmp_path)

    code = dispatch(["gc", "status", "--json", "--root", str(tmp_path)])
    out = capsys.readouterr().out

    assert code == 0
    payload = json.loads(out)
    assert set(payload) == {
        "candidates",
        "summary",
        "anchor",
        "commits_since",
        "threshold",
        "should_signal",
        "anchor_orphaned",
    }
    assert payload["threshold"] == 10
    assert payload["should_signal"] is False  # no anchor → no commits_since
    (cand,) = payload["candidates"]
    assert set(cand) == {
        "kind",
        "slug",
        "rel_path",
        "status",
        "signals",
        "tracked",
        "age_days",
        "recommendation",
        "reason",
    }
    assert cand["slug"] == "feat"
    assert cand["kind"] == "proposal"
    assert cand["status"] == "planned"
    assert "checklist-partial" in cand["signals"]


@pytest.mark.integration
def test_status_surfaces_anchor_orphaned_hint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    _commit_all(tmp_path)
    # Record an anchor unknown to the repo (a history rewrite orphaned it).
    state = context_dir / "gc" / "state.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        json.dumps({"anchor": "0123456789abcdef0123456789abcdef01234567"}),
        encoding="utf-8",
    )

    code = dispatch(["gc", "status", "--root", str(tmp_path)])
    out = capsys.readouterr().out

    assert code == 0
    assert "re-baseline" in out
    assert "gc stamp --to HEAD" in out


@pytest.mark.integration
def test_status_recommends_an_action_per_candidate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "gone", status="done")
    receipts = context_dir / "gc" / "closeouts"
    receipts.mkdir(parents=True)
    (receipts / "proposal-gone.json").write_text("{}\n", encoding="utf-8")
    _write_proposal(context_dir, "finished", status="planned")
    archive = context_dir / "proposals" / "_archive" / "old"
    archive.mkdir(parents=True)
    (archive / "spec.md").write_text("archived\n", encoding="utf-8")
    _write_proposal(
        context_dir, "active", status="in_progress", checklist=_CHECKLIST_PARTIAL
    )
    _commit_all(tmp_path)

    code = dispatch(["gc", "status", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert (
        "context gc status: 4 candidate(s): 1 delete, 1 close, 1 review, 1 keep" in out
    )
    assert "-> close:" in out

    code = dispatch(["gc", "status", "--json", "--root", str(tmp_path)])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert payload["summary"] == {"delete": 1, "close": 1, "review": 1, "keep": 1}


@pytest.mark.integration
def test_status_empty_reports_nothing_to_retire(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _init_repo(tmp_path)

    code = dispatch(["gc", "status", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "context gc status: ran, nothing to retire" in out


@pytest.mark.integration
def test_status_all_keep_reports_nothing_to_retire(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(
        context_dir, "active", status="in_progress", checklist=_CHECKLIST_PARTIAL
    )
    _commit_all(tmp_path)

    code = dispatch(["gc", "status", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "context gc status: ran, nothing to retire" in out


# ----- gc delete ------------------------------------------------------------


@pytest.mark.integration
def test_delete_dry_run_without_receipt_is_guard_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "material")
    (workspace / "notes.md").write_text("lesson\n", encoding="utf-8")
    _commit_all(tmp_path)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "material",
            "--root",
            str(tmp_path),
        ]
    )
    err = capsys.readouterr().err

    assert code == 2
    assert "knowledge review/closeout receipt required" in err
    assert workspace.exists()


@pytest.mark.integration
def test_delete_dry_run_closed_out_reports_would_delete(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _closed_out(tmp_path, context_dir, "shipped")
    before = workspace_inventory(workspace)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "shipped",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out

    assert code == 0
    assert "context gc delete (dry-run): would delete proposal --slug" in out
    assert "pass --yes to delete (nothing removed)" in out
    assert workspace_inventory(workspace) == before


@pytest.mark.integration
def test_delete_dry_run_untracked_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "scratch")

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "scratch",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out

    assert code == 0
    assert "refused" in out
    assert workspace.exists()


@pytest.mark.integration
def test_delete_dry_run_marks_files_git_cannot_restore(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "tidy")
    _commit_all(tmp_path)
    (workspace / "description.md").write_text("only copy\n", encoding="utf-8")
    args = ["gc", "delete", "--kind", "proposal", "--slug", "tidy"]

    assert dispatch([*args, "--root", str(tmp_path)]) == 0

    out = capsys.readouterr().out
    line = "not recoverable from git: .context/proposals/tidy/description.md"
    assert line in out
    assert "proposal.json" not in out
    assert workspace.is_dir()


@pytest.mark.integration
def test_delete_with_yes_removes_the_workspace(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "stale-plan")
    _commit_all(tmp_path)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "stale-plan",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out

    assert code == 0
    assert "removed" in out
    assert not workspace.exists()


@pytest.mark.integration
def test_delete_traversal_slug_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _init_repo(tmp_path)
    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "../../etc",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    err = capsys.readouterr().err
    assert code == 2
    assert "error:" in err


@pytest.mark.integration
def test_delete_archive_sentinel_slug_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    archive = context_dir / "proposals" / "_archive" / "child"
    archive.mkdir(parents=True)
    (archive / "spec.md").write_text("archived\n", encoding="utf-8")
    _commit_all(tmp_path)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "_archive",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    err = capsys.readouterr().err
    assert code == 2
    assert "error:" in err
    assert (context_dir / "proposals" / "_archive").exists()


@pytest.mark.integration
def test_delete_partial_proposal_refused_without_force_partial(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "half", checklist=_CHECKLIST_PARTIAL)
    _commit_all(tmp_path)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "half",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    err = capsys.readouterr().err
    assert code == 2
    assert "error:" in err
    assert workspace.exists()


@pytest.mark.integration
def test_delete_missing_target_exits_0_nothing_to_delete(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _init_repo(tmp_path)
    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "never-existed",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "nothing to delete" in out


@pytest.mark.integration
def test_delete_untracked_refused_without_allow_untracked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    # Never committed → untracked → recoverability refusal (exit 0, a guard
    # outcome, not a usage error).
    workspace = _write_proposal(context_dir, "scratch")

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "scratch",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "refused" in out
    assert workspace.exists()


@pytest.mark.integration
def test_delete_untracked_removed_with_allow_untracked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "scratch")

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "scratch",
            "--yes",
            "--allow-untracked",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "removed" in out
    assert not workspace.exists()


@pytest.mark.integration
def test_delete_requires_kind(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _init_repo(tmp_path)
    code = dispatch(["gc", "delete", "--slug", "x", "--root", str(tmp_path)])
    err = capsys.readouterr().err
    assert code == 2
    assert "--kind" in err


@pytest.mark.integration
def test_delete_requires_slug_or_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _init_repo(tmp_path)
    code = dispatch(["gc", "delete", "--kind", "proposal", "--root", str(tmp_path)])
    err = capsys.readouterr().err
    assert code == 2
    assert "--slug" in err or "--path" in err


# ----- gc closeout ----------------------------------------------------------


@pytest.mark.integration
def test_closeout_draft_never_overwrites_and_rejects_bad_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "drafted", status="planned")
    _commit_all(tmp_path)
    draft_args = [
        "gc",
        "closeout",
        "--kind",
        "proposal",
        "--slug",
        "drafted",
        "--draft",
        "--root",
        str(tmp_path),
    ]
    assert dispatch(draft_args) == 0
    draft = context_dir / "cache" / "gc" / "closeout-proposal-drafted.json"
    first = draft.read_bytes()
    capsys.readouterr()

    assert dispatch(draft_args) == 2
    assert "draft exists" in capsys.readouterr().err
    assert draft.read_bytes() == first

    bad_slug = [*draft_args[:5], "../x", *draft_args[6:]]
    assert dispatch(bad_slug) == 2
    missing = [*draft_args[:5], "nope", *draft_args[6:]]
    assert dispatch(missing) == 2
    both = [*draft_args, "--manifest", str(draft)]
    assert dispatch(both) == 2


@pytest.mark.integration
def test_closeout_flow_status_to_gc_delete(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "retire-me", status="planned")
    (workspace / "notes.md").write_text("notes\n", encoding="utf-8")
    (context_dir / "INDEX.md").write_text(
        "- .context/proposals/retire-me/notes.md\n", encoding="utf-8"
    )
    _commit_all(tmp_path)

    assert dispatch(["gc", "status", "--root", str(tmp_path)]) == 0
    assert "-> close:" in capsys.readouterr().out

    assert (
        dispatch(
            [
                "gc",
                "closeout",
                "--draft",
                "--kind",
                "proposal",
                "--slug",
                "retire-me",
                "--root",
                str(tmp_path),
            ]
        )
        == 0
    )
    draft = context_dir / "cache" / "gc" / "closeout-proposal-retire-me.json"
    assert draft.exists()
    _fill_draft(draft)

    assert (
        dispatch(
            [
                "gc",
                "closeout",
                "--kind",
                "proposal",
                "--slug",
                "retire-me",
                "--manifest",
                str(draft),
                "--root",
                str(tmp_path),
            ]
        )
        == 0
    )
    _commit_all(tmp_path)

    assert (
        dispatch(
            [
                "gc",
                "delete",
                "--kind",
                "proposal",
                "--slug",
                "retire-me",
                "--root",
                str(tmp_path),
            ]
        )
        == 0
    )
    assert "would delete" in capsys.readouterr().out

    assert (
        dispatch(
            [
                "gc",
                "delete",
                "--kind",
                "proposal",
                "--slug",
                "retire-me",
                "--yes",
                "--root",
                str(tmp_path),
            ]
        )
        == 0
    )
    assert not workspace.exists()
    assert (context_dir / "gc" / "closeouts" / "proposal-retire-me.json").exists()


# ----- gc stamp -------------------------------------------------------------


@pytest.mark.integration
def test_stamp_writes_anchor_and_zeroes_commits_since(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "feat")
    head = _commit_all(tmp_path)

    code = dispatch(["gc", "stamp", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert head in out

    # The committed anchor lands at .context/gc/state.json.
    state = json.loads((context_dir / "gc" / "state.json").read_text(encoding="utf-8"))
    assert state == {"anchor": head}

    # A subsequent status reports commits_since == 0 (anchor == HEAD).
    dispatch(["gc", "status", "--json", "--root", str(tmp_path)])
    payload = json.loads(capsys.readouterr().out)
    assert payload["commits_since"] == 0


# --- gc signal


@pytest.mark.integration
def test_signal_emits_over_threshold_then_silent_same_session(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    context_dir = _init_repo(tmp_path)
    (tmp_path / "a.py").write_text("x = 0\n", encoding="utf-8")
    anchor = _commit_all(tmp_path, "init")
    # Anchor far enough back that the default threshold (10) is crossed.
    state = context_dir / "gc" / "state.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"anchor": anchor}), encoding="utf-8")
    for i in range(10):
        (tmp_path / "a.py").write_text(f"x = {i + 1}\n", encoding="utf-8")
        _commit_all(tmp_path, f"c{i}")

    monkeypatch.setenv(_SESSION_ENV, "session-A")

    code = dispatch(["gc", "signal", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "commits since last hygiene sweep" in out
    assert "/dummyindex-gc" in out

    # Same session id → fire-once memo suppresses the second call (silent).
    code2 = dispatch(["gc", "signal", "--root", str(tmp_path)])
    out2 = capsys.readouterr().out
    assert code2 == 0
    assert out2.strip() == ""


@pytest.mark.integration
def test_signal_silent_under_threshold(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    context_dir = _init_repo(tmp_path)
    (tmp_path / "a.py").write_text("x = 0\n", encoding="utf-8")
    anchor = _commit_all(tmp_path, "init")
    state = context_dir / "gc" / "state.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"anchor": anchor}), encoding="utf-8")
    # Only 2 commits past the anchor — well under the default threshold of 10.
    for i in range(2):
        (tmp_path / "a.py").write_text(f"x = {i + 1}\n", encoding="utf-8")
        _commit_all(tmp_path, f"c{i}")

    monkeypatch.setenv(_SESSION_ENV, "session-B")

    code = dispatch(["gc", "signal", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert out.strip() == ""


@pytest.mark.integration
def test_signal_nudges_on_orphaned_anchor(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _orphan_anchor(tmp_path)
    monkeypatch.setenv(_SESSION_ENV, "s-orph")

    code = dispatch(["gc", "signal", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    assert (
        "GC anchor orphaned (history rewrite) — run /dummyindex-gc, "
        "then gc stamp --to HEAD" in out
    )


@pytest.mark.integration
def test_status_json_orphaned_anchor_should_signal(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _orphan_anchor(tmp_path)

    code = dispatch(["gc", "status", "--json", "--root", str(tmp_path)])
    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert payload["should_signal"] is True


def _write_equipment_task_item(tmp_path: Path, context_dir: Path) -> None:
    """One pristine task-scoped specialist whose only ref (p1) is done."""
    from dummyindex.context.domains.equip.constants import SCHEMA_VERSION
    from dummyindex.context.domains.equip.enums import (
        EquipmentKind,
        EquipmentScope,
        EquipmentSource,
        RequestedBy,
    )
    from dummyindex.context.domains.equip.lifecycle.hashing import content_hash
    from dummyindex.context.domains.equip.lifecycle.manifest import write_manifest
    from dummyindex.context.domains.equip.models import (
        EquipmentItem,
        EquipmentManifest,
    )

    body = "# impl\n"
    rel = ".claude/agents/impl-p1.md"
    (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / rel).write_text(body, encoding="utf-8")
    item = EquipmentItem(
        kind=EquipmentKind.AGENT,
        name="impl-p1",
        path=rel,
        source=EquipmentSource.GENERATED,
        subagent_type="impl-p1",
        version="1.0.0",
        origin_hash=content_hash(body),
        scope=EquipmentScope.TASK,
        requested_by=RequestedBy.PROPOSAL,
        task_refs=("proposal:p1",),
    )
    write_manifest(
        context_dir,
        EquipmentManifest(schema_version=SCHEMA_VERSION, items=(item,)),
    )


@pytest.mark.integration
def test_signal_nudge_counts_equipment_candidates(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    context_dir = _orphan_anchor(tmp_path)
    _write_proposal(context_dir, "p1", status="done")
    _write_equipment_task_item(tmp_path, context_dir)
    monkeypatch.setenv(_SESSION_ENV, "s-equip-text")

    code = dispatch(["gc", "signal", "--root", str(tmp_path)])
    out = capsys.readouterr().out

    assert code == 0
    assert out.strip().endswith("(1 equipment candidate(s))")


@pytest.mark.integration
def test_signal_json_reports_equipment_count_when_firing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    context_dir = _orphan_anchor(tmp_path)
    _write_proposal(context_dir, "p1", status="done")
    _write_equipment_task_item(tmp_path, context_dir)
    monkeypatch.setenv(_SESSION_ENV, "s-equip-json")

    code = dispatch(["gc", "signal", "--json", "--root", str(tmp_path)])
    payload = json.loads(capsys.readouterr().out)

    assert code == 0
    assert payload == {"should_signal": True, "equipment_candidates": 1}


@pytest.mark.integration
def test_signal_json_equipment_count_is_null_when_silent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "p1", status="done")
    _write_equipment_task_item(tmp_path, context_dir)

    code = dispatch(["gc", "signal", "--json", "--root", str(tmp_path)])
    payload = json.loads(capsys.readouterr().out)

    assert code == 0
    assert payload == {"should_signal": False, "equipment_candidates": None}


# ----- verb dispatch / usage ------------------------------------------------


@pytest.mark.unit
def test_unknown_verb_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = dispatch(["gc", "frobnicate", "--root", str(tmp_path)])
    err = capsys.readouterr().err
    assert code == 2
    assert "unknown gc verb" in err


@pytest.mark.unit
def test_no_verb_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    code = dispatch(["gc"])
    err = capsys.readouterr().err
    assert code == 2
    assert "usage:" in err


@pytest.mark.integration
def test_status_missing_context_exits_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A directory with no .context/ at all.
    code = dispatch(["gc", "status", "--root", str(tmp_path)])
    err = capsys.readouterr().err
    assert code == 2
    assert "not found" in err


# ----- gc delete --kind equipment -------------------------------------------


def _seed_equipment(tmp_path: Path, *, body: str = "# impl\n") -> Path:
    """One pristine generated agent at the canonical path, plus its adapter."""
    from dummyindex.context.domains.equip.constants import SCHEMA_VERSION
    from dummyindex.context.domains.equip.enums import (
        EquipmentKind,
        EquipmentScope,
        EquipmentSource,
        RequestedBy,
    )
    from dummyindex.context.domains.equip.generate.adapters import (
        native_adapter_content,
    )
    from dummyindex.context.domains.equip.lifecycle.hashing import content_hash
    from dummyindex.context.domains.equip.lifecycle.manifest import write_manifest
    from dummyindex.context.domains.equip.models import (
        EquipmentItem,
        EquipmentManifest,
    )

    context_dir = tmp_path / ".context"
    item = EquipmentItem(
        kind=EquipmentKind.AGENT,
        name="impl-p1",
        path=".context/equipment/impl-p1.md",
        source=EquipmentSource.GENERATED,
        subagent_type="impl-p1",
        version="1.0.0",
        origin_hash=content_hash("# impl\n"),
        scope=EquipmentScope.PROJECT,
        requested_by=RequestedBy.PROPOSAL,
    )
    body_path = tmp_path / item.path
    body_path.parent.mkdir(parents=True, exist_ok=True)
    body_path.write_text(body, encoding="utf-8")
    adapter = tmp_path / ".claude" / "agents" / "impl-p1.md"
    adapter.parent.mkdir(parents=True, exist_ok=True)
    adapter.write_text(native_adapter_content(item), encoding="utf-8")
    write_manifest(
        context_dir, EquipmentManifest(schema_version=SCHEMA_VERSION, items=(item,))
    )
    return body_path


@pytest.mark.unit
def test_equipment_delete_yes_removes_body_and_adapter(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    body = _seed_equipment(tmp_path)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "equipment",
            "--slug",
            "impl-p1",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out

    assert code == 0
    assert "removed equipment --slug impl-p1" in out
    assert not body.exists()
    assert not (tmp_path / ".claude" / "agents" / "impl-p1.md").exists()


@pytest.mark.unit
def test_equipment_delete_without_yes_is_a_dry_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    body = _seed_equipment(tmp_path)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "equipment",
            "--slug",
            "impl-p1",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out

    assert code == 0
    assert "would delete equipment --slug impl-p1" in out
    assert ".context/equipment/impl-p1.md" in out
    assert "pass --yes to delete (nothing removed)" in out
    assert body.is_file()


@pytest.mark.unit
def test_equipment_user_modified_body_exits_2_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    body = _seed_equipment(tmp_path, body="# hand-edited\n")

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "equipment",
            "--slug",
            "impl-p1",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    err = capsys.readouterr().err

    assert code == 2
    assert "edited since generation" in err
    assert body.read_text(encoding="utf-8") == "# hand-edited\n"
    assert (tmp_path / ".claude" / "agents" / "impl-p1.md").is_file()


@pytest.mark.unit
def test_equipment_user_modified_body_removed_with_force(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    body = _seed_equipment(tmp_path, body="# hand-edited\n")

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "equipment",
            "--slug",
            "impl-p1",
            "--yes",
            "--force",
            "--root",
            str(tmp_path),
        ]
    )

    assert code == 0
    assert not body.exists()


@pytest.mark.unit
def test_equipment_slug_leaves_same_named_audit_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _seed_equipment(tmp_path)
    decoy = tmp_path / ".context" / "audits" / "impl-p1" / "report.md"
    decoy.parent.mkdir(parents=True)
    decoy.write_text("# findings\n", encoding="utf-8")

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "equipment",
            "--slug",
            "impl-p1",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )

    assert code == 0
    assert decoy.read_text(encoding="utf-8") == "# findings\n"


@pytest.mark.unit
def test_force_rejected_for_workspace_kinds(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _init_repo(tmp_path)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "proposal",
            "--slug",
            "x",
            "--force",
            "--root",
            str(tmp_path),
        ]
    )
    err = capsys.readouterr().err

    assert code == 2
    assert "--force applies to --kind equipment only" in err


@pytest.mark.integration
def test_signal_nudge_survives_equipment_count_failure(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dummyindex.context.domains.gc import equipment as equipment_mod

    context_dir = _orphan_anchor(tmp_path)
    _write_proposal(context_dir, "p1", status="done")

    def _raise(_context_dir: Path):
        raise OSError("unreadable equipment file")

    monkeypatch.setattr(equipment_mod, "enumerate_equipment_candidates", _raise)
    monkeypatch.setenv(_SESSION_ENV, "s-equip-fail")

    code = dispatch(["gc", "signal", "--root", str(tmp_path)])
    out = capsys.readouterr().out

    assert code == 0
    assert "GC anchor orphaned" in out
    assert "equipment candidate" not in out


def test_equipment_delete_prints_config_warning_on_success(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_equipment_task_item(tmp_path, context_dir)
    (context_dir / "config.toml").write_text(
        "[dummyindex\nschema_version = = 1\n", encoding="utf-8"
    )
    _commit_all(tmp_path)

    code = dispatch(
        [
            "gc",
            "delete",
            "--kind",
            "equipment",
            "--slug",
            "impl-p1",
            "--yes",
            "--root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out

    assert code == 0
    assert "removed" in out
    assert "warning:" in out
    assert "config.toml unreadable" in out


# ----- gc delete --auto -----------------------------------------------------


def _auto_args(tmp_path: Path, *extra: str, kind: str = "proposal") -> list[str]:
    return [
        "gc",
        "delete",
        "--kind",
        kind,
        "--slug",
        "tidy",
        "--auto",
        "--root",
        str(tmp_path),
        *extra,
    ]


def test_delete_auto_removes_committed_clean_and_prints_restore(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "tidy")
    sha = _commit_all(tmp_path)

    assert dispatch(_auto_args(tmp_path)) == 0

    out = capsys.readouterr().out
    assert not workspace.exists()
    assert f"git restore --source={sha} -- .context/proposals/tidy" in out


def test_delete_auto_refusal_exits_nonzero_and_asks_for_confirmation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "tidy")

    assert dispatch(_auto_args(tmp_path)) == 2

    err = capsys.readouterr().err
    assert "not committed and clean" in err
    assert "--yes" in err
    assert workspace.is_dir()


def test_delete_auto_after_closeout_needs_the_commit_the_skill_names(
    tmp_path: Path,
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _closed_out(tmp_path, context_dir, "tidy", commit=False)
    assert dispatch(_auto_args(tmp_path)) == 2

    _git(tmp_path, "add", ".context/proposals/tidy", ".context/gc/closeouts")
    _git(tmp_path, "commit", "-qm", "closeout")

    assert dispatch(_auto_args(tmp_path)) == 0
    assert not workspace.exists()


@pytest.mark.parametrize(
    "extra", [["--yes"], ["--allow-untracked"], ["--force-partial"], ["--force"]]
)
def test_delete_auto_rejects_confirm_flags(tmp_path: Path, extra: list[str]) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "tidy")
    _commit_all(tmp_path)

    assert dispatch(_auto_args(tmp_path, *extra)) == 2
    assert workspace.is_dir()


def test_delete_auto_never_applies_to_equipment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _init_repo(tmp_path)

    assert dispatch(_auto_args(tmp_path, kind="equipment")) == 2
    assert "--auto" in capsys.readouterr().err


@pytest.mark.parametrize("confirm", ["--yes", "--auto"])
@pytest.mark.parametrize("kind", ["proposal", "audit"])
def test_delete_kind_root_by_path_exits_nonzero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], kind: str, confirm: str
) -> None:
    context_dir = _init_repo(tmp_path)
    root = context_dir / f"{kind}s"

    code = dispatch(
        ["gc", "delete", "--kind", kind, "--path", str(root), confirm]
        + ["--root", str(tmp_path)]
    )

    assert code == 2
    assert "whole workspace" in capsys.readouterr().err
    assert root.is_dir()


# ----- gc delete --kind council ----------------------------------------------

_COUNCIL_LOG = "_council-log.json"


def _write_council(context_dir: Path, feature: str, *, log: bool = False) -> Path:
    council = context_dir / "features" / feature / "council"
    council.mkdir(parents=True)
    (council / "01-dev-draft.md").write_text("draft\n", encoding="utf-8")
    if log:
        (context_dir / ".gitignore").write_text(f"{_COUNCIL_LOG}\n", encoding="utf-8")
        append_log(
            context_dir / "features",
            feature_id=feature,
            stage=1,
            agent="dev",
            status="complete",
        )
    return council


def _council_args(tmp_path: Path, slug: str, *extra: str) -> list[str]:
    return [
        "gc",
        "delete",
        "--kind",
        "council",
        "--slug",
        slug,
        "--root",
        str(tmp_path),
        *extra,
    ]


@pytest.mark.parametrize("feature", ["build-loop", "my_feat", "council"])
def test_delete_council_takes_every_slug_status_prints(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], feature: str
) -> None:
    context_dir = _init_repo(tmp_path)
    council = _write_council(context_dir, feature)
    spec = council.parent / "spec.md"
    spec.write_text("spec\n", encoding="utf-8")
    audit = _write_audit(context_dir, feature)  # same slug, never touched
    _commit_all(tmp_path)
    assert dispatch(["gc", "status", "--json", "--root", str(tmp_path)]) == 0
    rows = json.loads(capsys.readouterr().out)["candidates"]
    (slug,) = [r["slug"] for r in rows if r["kind"] == "council"]

    assert dispatch(_council_args(tmp_path, slug)) == 0
    assert f"would delete council --slug {feature}" in capsys.readouterr().out
    assert council.is_dir()

    assert dispatch(_council_args(tmp_path, slug, "--yes")) == 0
    assert not council.exists()
    assert spec.is_file() and audit.is_dir()


def test_delete_council_keeps_the_stage_log(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    council = _write_council(context_dir, "f", log=True)
    _commit_all(tmp_path)

    assert dispatch(_council_args(tmp_path, "f")) == 0
    out = capsys.readouterr().out
    assert f"keeps {_COUNCIL_LOG}" in out
    assert "not recoverable from git" not in out

    assert dispatch(_council_args(tmp_path, "f", "--yes")) == 0
    assert [p.name for p in council.iterdir()] == [_COUNCIL_LOG]
    assert is_stage_complete(context_dir / "features", "f", 1)

    capsys.readouterr()
    assert dispatch(_council_args(tmp_path, "f", "--yes")) == 0
    assert "nothing to delete" in capsys.readouterr().out


@pytest.mark.parametrize("log", [False, True])
def test_delete_council_auto_restores_from_git(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], log: bool
) -> None:
    context_dir = _init_repo(tmp_path)
    council = _write_council(context_dir, "f", log=log)
    sha = _commit_all(tmp_path)

    assert dispatch(_council_args(tmp_path, "f", "--auto")) == 0

    assert not (council / "01-dev-draft.md").exists()
    rel = ".context/features/f/council"
    assert f"git restore --source={sha} -- {rel}" in capsys.readouterr().out
    _git(tmp_path, "restore", f"--source={sha}", "--", rel)
    assert (council / "01-dev-draft.md").is_file()


@pytest.mark.parametrize("extra_file", ["02-uncommitted.md", "01-dev-draft.md"])
def test_delete_council_auto_refuses_what_git_cannot_restore(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], extra_file: str
) -> None:
    context_dir = _init_repo(tmp_path)
    council = _write_council(context_dir, "f")
    _write_audit(context_dir, "f")
    _commit_all(tmp_path)
    (council / extra_file).write_text("changed\n", encoding="utf-8")

    assert dispatch(_council_args(tmp_path, "f", "--auto")) == 2

    err = capsys.readouterr().err
    assert "not committed and clean" in err
    assert "--yes" in err and "receipt" not in err
    assert (council / extra_file).is_file()


def test_delete_council_untracked_needs_allow_untracked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = _init_repo(tmp_path)
    council = _write_council(context_dir, "f")

    assert dispatch(_council_args(tmp_path, "f", "--yes")) == 0
    assert "refused" in capsys.readouterr().out
    assert council.is_dir()

    assert dispatch(_council_args(tmp_path, "f", "--yes", "--allow-untracked")) == 0
    assert not council.exists()


@pytest.mark.parametrize("slug", ["_scratch", ".", "..", "../f", "F", " f", "a.b"])
def test_delete_council_rejects_a_bad_slug(tmp_path: Path, slug: str) -> None:
    context_dir = _init_repo(tmp_path)
    council = _write_council(context_dir, "f")
    scratch = _write_council(context_dir, "_scratch")

    args = _council_args(tmp_path, slug, "--yes", "--allow-untracked")
    assert dispatch(args) == 2
    assert council.is_dir() and scratch.is_dir()


def test_delete_council_rejects_path(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    council = _write_council(context_dir, "f")

    args = ["gc", "delete", "--kind", "council", "--path", str(council)]
    assert dispatch([*args, "--root", str(tmp_path), "--yes"]) == 2
    assert council.is_dir()


@pytest.mark.parametrize("linked", ["features/f", "features/f/council"])
def test_delete_council_rejects_a_linked_dir(tmp_path: Path, linked: str) -> None:
    context_dir = _init_repo(tmp_path)
    outside = tmp_path / "outside"
    leaf = outside / "council" if linked == "features/f" else outside
    leaf.mkdir(parents=True)
    (leaf / "keep.md").write_text("keep\n", encoding="utf-8")
    link = context_dir / linked
    link.parent.mkdir(parents=True, exist_ok=True)
    _link_dir(link, outside)

    args = _council_args(tmp_path, "f", "--yes", "--allow-untracked")
    assert dispatch(args) == 2
    assert (leaf / "keep.md").is_file()


def _link_dir(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        if sys.platform != "win32":
            pytest.skip("cannot create a symlink")
        import _winapi

        _winapi.CreateJunction(str(target), str(link))


def test_delete_council_auto_refuses_a_changed_tracked_log(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    council = _write_council(context_dir, "f")
    (council / _COUNCIL_LOG).write_text("{}\n", encoding="utf-8")
    _commit_all(tmp_path)
    (council / _COUNCIL_LOG).write_text('{"entries": []}\n', encoding="utf-8")

    # The printed `git restore` of the folder would revert the uncommitted log.
    assert dispatch(_council_args(tmp_path, "f", "--auto")) == 2
    assert (council / "01-dev-draft.md").is_file()
