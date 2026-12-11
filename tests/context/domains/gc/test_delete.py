"""Unit tests for ``gc.delete.delete_workspace`` — the bounded destructive op.

Security-sensitive: the only GC verb that removes data. Every guard (slug →
sentinel → realpath → liveness → recoverability → rmtree) has a refusal test
asserting **nothing was deleted**. Fixtures are a synthetic ``.context/`` under
``tmp_path`` (never this repo's); the recoverability guard reads ``git
ls-files``, so those cases need a real ``git init`` repo there.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.domains.audit.errors import AuditSlugError
from dummyindex.context.domains.gc import delete as gc_delete
from dummyindex.context.domains.gc.delete import delete_workspace
from dummyindex.context.domains.gc.enums import CandidateKind
from dummyindex.context.domains.gc.errors import GcPathError, GcTargetError
from dummyindex.context.domains.gc.recoverable import unrecoverable_files
from dummyindex.context.domains.proposals.errors import ProposalSlugError

# A complete checklist (every box ticked) — liveness must NOT refuse this.
_CHECKLIST_DONE = (
    "# Checklist — done\n\n- [x] First item done.\n- [x] Second item done.\n"
)

# A partial checklist (some boxes unchecked) — liveness MUST refuse this.
_CHECKLIST_PARTIAL = (
    "# Checklist — partial\n\n- [x] First item done.\n- [ ] Second item still open.\n"
)


# --- helpers


def _git(repo_root: Path, *args: str) -> None:
    """Run ``git -C <repo_root> <args>`` for fixture setup (raises on failure)."""
    subprocess.run(
        ["git", "-C", str(repo_root), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def _init_repo(tmp_path: Path) -> Path:
    """Create ``<tmp>/repo`` as a real git repo and return its ``.context/`` dir.

    ``context_dir.parent`` is the repo root, mirroring the real layout the
    recoverability guard assumes (``repo_root = context_dir.parent``).
    """
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    _git(repo_root, "init", "-q")
    _git(repo_root, "config", "user.email", "test@example.com")
    _git(repo_root, "config", "user.name", "Test")
    context_dir = repo_root / ".context"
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
    """Create ``proposals/<slug>/`` with ``proposal.json`` + ``checklist.md``."""
    workspace = context_dir / "proposals" / slug
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "proposal.json").write_text(
        json.dumps({"slug": slug, "title": slug, "status": status}, indent=2) + "\n",
        encoding="utf-8",
    )
    (workspace / "checklist.md").write_text(checklist, encoding="utf-8")
    return workspace


def _commit_all(repo_root: Path) -> None:
    """Stage + commit everything so ``git ls-files`` sees the workspace tracked."""
    _git(repo_root, "add", "-A")
    _git(repo_root, "commit", "-q", "-m", "fixture")


# --- happy path


@pytest.mark.unit
def test_tracked_complete_proposal_is_deleted(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature")
    _commit_all(context_dir.parent)

    result = delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="live-feature"
    )

    assert result.deleted is True
    assert result.refused is False
    assert result.untracked is False
    assert not workspace.exists()


@pytest.mark.unit
@pytest.mark.parametrize("kind", [CandidateKind.PROPOSAL, CandidateKind.AUDIT])
def test_active_project_writer_refuses_retirement_until_retried(
    tmp_path: Path, monkeypatch, kind: CandidateKind
) -> None:
    from dummyindex.context.domains.proposals import closeout_workspace
    from dummyindex.context.domains.proposals.retirement import workspace_inventory
    from dummyindex.context.shared.guard import project_lock

    context_dir = tmp_path / ".context"
    if kind == CandidateKind.PROPOSAL:
        workspace = _write_proposal(context_dir, "closed-work")
    else:
        workspace = context_dir / "audits/closed-work"
        workspace.mkdir(parents=True)
        (workspace / "audit.json").write_text("{}\n", encoding="utf-8")
    closeout_workspace(
        context_dir,
        kind.value,
        "closed-work",
        {"reviewed_files": workspace_inventory(workspace)},
    )
    monkeypatch.setattr(
        "dummyindex.context.domains.gc.delete._is_tracked", lambda *_args: True
    )
    with project_lock(tmp_path), pytest.raises(GcTargetError, match="writer.*retry"):
        delete_workspace(context_dir, kind=kind, slug="closed-work")
    assert workspace.is_dir()
    assert delete_workspace(context_dir, kind=kind, slug="closed-work").deleted


@pytest.mark.unit
def test_retirement_guards_execute_under_shared_project_lock(
    tmp_path: Path, monkeypatch
) -> None:
    import dummyindex.context.domains.gc.delete as module
    from dummyindex.context.shared.errors import EvolveError
    from dummyindex.context.shared.guard import project_lock

    context_dir = tmp_path / ".context"
    workspace = _write_proposal(context_dir, "closed-work")
    monkeypatch.setattr(module, "_is_tracked", lambda *_args: True)
    original = module.retirement_block
    guarded = []

    def guarded_retirement(*args, **kwargs):
        with pytest.raises(EvolveError, match="writer.*retry"), project_lock(tmp_path):
            pytest.fail("retirement guard ran without the project writer lock")
        guarded.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "retirement_block", guarded_retirement)
    assert delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="closed-work"
    ).deleted
    assert guarded == [True]
    assert not workspace.exists()


# ----- dry-run: same guards, no lock, no delete -----------------------------


@pytest.mark.unit
def test_dry_run_reports_would_delete_without_removing(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature")
    _commit_all(context_dir.parent)

    result = delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="live-feature", dry_run=True
    )

    assert result.would_delete is True
    assert result.deleted is False
    assert workspace.is_dir()


@pytest.mark.unit
def test_dry_run_refuses_receipt_less_material_proposal(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "material-work")
    (workspace / "notes.md").write_text(
        "# Notes\n\nReal design notes that need a closeout receipt.\n",
        encoding="utf-8",
    )
    _commit_all(context_dir.parent)

    with pytest.raises(
        GcTargetError, match="knowledge review/closeout receipt required"
    ):
        delete_workspace(
            context_dir,
            kind=CandidateKind.PROPOSAL,
            slug="material-work",
            dry_run=True,
        )

    assert workspace.is_dir()


@pytest.mark.unit
def test_dry_run_does_not_take_project_lock(tmp_path: Path) -> None:
    from dummyindex.context.shared.guard import project_lock

    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature")
    _commit_all(context_dir.parent)

    with project_lock(context_dir.parent):
        result = delete_workspace(
            context_dir,
            kind=CandidateKind.PROPOSAL,
            slug="live-feature",
            dry_run=True,
        )
        assert result.would_delete is True
        with pytest.raises(GcTargetError, match="writer.*retry"):
            delete_workspace(
                context_dir,
                kind=CandidateKind.PROPOSAL,
                slug="live-feature",
            )

    assert workspace.is_dir()


@pytest.mark.unit
def test_dry_run_untracked_target_is_refused_not_would_delete(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "scratch")
    # Never committed -> untracked.

    result = delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="scratch", dry_run=True
    )

    assert result.refused is True
    assert result.would_delete is False
    assert result.deleted is False
    assert workspace.is_dir()


# ----- guard 1: slug validation (out-of-charset traversal) ------------------


@pytest.mark.unit
def test_traversal_slug_raises_proposal_slug_error(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    # A sibling that traversal could reach if the guard were absent.
    victim = context_dir / "proposals" / "victim"
    victim.mkdir(parents=True)

    with pytest.raises(ProposalSlugError):
        delete_workspace(context_dir, kind=CandidateKind.PROPOSAL, slug="../../etc")

    # The slug guard fires before any path work, so nothing is removed.
    assert victim.exists()


@pytest.mark.unit
def test_traversal_slug_raises_audit_slug_error_for_audit_kind(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    with pytest.raises(AuditSlugError):
        delete_workspace(context_dir, kind=CandidateKind.AUDIT, slug="../../etc")


# --- guard 2: sentinel reject (the critical _archive case)


@pytest.mark.unit
def test_archive_sentinel_slug_raises_gc_target_error(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    # `_archive` is charset-VALID and resolves INSIDE the root, so guard 3
    # cannot catch it — guard 2 must. Give it real children to prove they live.
    archive = context_dir / "proposals" / "_archive" / "ponytail-improvements"
    archive.mkdir(parents=True)
    (archive / "spec.md").write_text("archived\n", encoding="utf-8")

    with pytest.raises(GcTargetError):
        delete_workspace(context_dir, kind=CandidateKind.PROPOSAL, slug="_archive")

    assert (context_dir / "proposals" / "_archive").exists()
    assert archive.exists()


@pytest.mark.unit
def test_leading_underscore_slug_raises_gc_target_error(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    sentinel = context_dir / "proposals" / "_"
    sentinel.mkdir(parents=True)

    with pytest.raises(GcTargetError):
        delete_workspace(context_dir, kind=CandidateKind.PROPOSAL, slug="_")

    assert sentinel.exists()


# --- guard 3: realpath containment (symlink escape)


@pytest.mark.unit
def test_symlinked_path_escaping_root_raises_gc_path_error(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    # A real directory OUTSIDE the .context root that must never be deleted.
    outside = tmp_path / "outside-target"
    outside.mkdir()
    (outside / "precious.txt").write_text("do not delete\n", encoding="utf-8")

    # A workspace dir under proposals/ that is actually a symlink to `outside`.
    link = context_dir / "proposals" / "sneaky"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError as exc:
        if getattr(exc, "winerror", None) != 1314:
            raise
        # Windows junctions need no symlink privilege and exercise the same escape.
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(outside)],
            check=True,
            capture_output=True,
        )

    with pytest.raises(GcPathError):
        delete_workspace(context_dir, kind=CandidateKind.PROPOSAL, path=str(link))

    # The escape is refused: neither the symlink target nor its contents go.
    assert outside.exists()
    assert (outside / "precious.txt").exists()


# --- guard 4: liveness (in_progress / partial checklist)


@pytest.mark.unit
def test_in_progress_proposal_refused_without_force_partial(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "wip", status="in_progress")
    _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError):
        delete_workspace(context_dir, kind=CandidateKind.PROPOSAL, slug="wip")

    assert workspace.exists()


@pytest.mark.unit
def test_partial_checklist_proposal_refused_without_force_partial(
    tmp_path: Path,
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(
        context_dir, "half-done", status="done", checklist=_CHECKLIST_PARTIAL
    )
    _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError):
        delete_workspace(context_dir, kind=CandidateKind.PROPOSAL, slug="half-done")

    assert workspace.exists()


@pytest.mark.unit
def test_in_progress_proposal_deleted_with_force_partial(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "wip", status="in_progress")
    _commit_all(context_dir.parent)

    result = delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="wip", force_partial=True
    )

    assert result.deleted is True
    assert not workspace.exists()


@pytest.mark.unit
def test_partial_checklist_proposal_deleted_with_force_partial(
    tmp_path: Path,
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(
        context_dir, "half-done", status="done", checklist=_CHECKLIST_PARTIAL
    )
    _commit_all(context_dir.parent)

    result = delete_workspace(
        context_dir,
        kind=CandidateKind.PROPOSAL,
        slug="half-done",
        force_partial=True,
    )

    assert result.deleted is True
    assert not workspace.exists()


# --- guard 5: recoverability (git-tracked vs untracked)


@pytest.mark.unit
def test_untracked_workspace_refused_without_allow_untracked(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    # Created but never committed → git ls-files misses it → untracked.
    workspace = _write_proposal(context_dir, "scratch")
    # NOTE: no _commit_all() here.

    result = delete_workspace(context_dir, kind=CandidateKind.PROPOSAL, slug="scratch")

    assert result.deleted is False
    assert result.refused is True
    assert result.untracked is True
    assert result.reason is not None
    assert "allow_untracked" in result.reason
    # Refusal must not delete.
    assert workspace.exists()


@pytest.mark.unit
def test_untracked_workspace_deleted_with_allow_untracked(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "scratch")
    # Never committed → untracked.

    result = delete_workspace(
        context_dir,
        kind=CandidateKind.PROPOSAL,
        slug="scratch",
        allow_untracked=True,
    )

    assert result.deleted is True
    assert result.untracked is True
    assert not workspace.exists()


# --- missing dir: idempotent no-op (NOT an error)


@pytest.mark.unit
def test_missing_dir_is_idempotent_no_op(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    # No such workspace on disk.

    result = delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="never-existed"
    )

    assert result.deleted is False
    assert result.refused is False
    assert result.reason is not None
    assert "nothing to delete" in result.reason


# --- budget ledgers: never a dependency, rows leave with the workspace

_LEDGERS = (".context/style-budget.txt", ".context/doc-budget.txt")


def _write_ledgers(repo_root: Path, slug: str) -> tuple[bytes, bytes]:
    """Write both ledgers; return the bytes before and after ``slug`` is retired."""
    gone = f".context/proposals/{slug}/checklist.md\t2\r\n".encode()
    head = b"# ruleset 1\r\n.context/PROJECT.md\t1\r\n"
    # A sibling whose slug extends this one, and rows out of sort order.
    tail = f".context/proposals/{slug}-two/plan.md\t3\r\n.context/a.md\t4\r\n"
    before, after = head + gone + tail.encode(), head + tail.encode()
    for rel in _LEDGERS:
        (repo_root / rel).write_bytes(before)
    return before, after


@pytest.mark.unit
def test_ledger_rows_do_not_block_and_leave_with_the_workspace(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature")
    _, after = _write_ledgers(context_dir.parent, "live-feature")
    _commit_all(context_dir.parent)

    result = delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="live-feature"
    )

    assert result.deleted is True
    assert result.reason is None
    assert not workspace.exists()
    for rel in _LEDGERS:
        assert (context_dir.parent / rel).read_bytes() == after


@pytest.mark.unit
def test_dry_run_leaves_ledger_rows(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "live-feature")
    before, _ = _write_ledgers(context_dir.parent, "live-feature")
    _commit_all(context_dir.parent)

    result = delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="live-feature", dry_run=True
    )

    assert result.would_delete is True
    for rel in _LEDGERS:
        assert (context_dir.parent / rel).read_bytes() == before


@pytest.mark.unit
def test_failed_ledger_prune_warns_after_the_delete(
    tmp_path: Path, monkeypatch
) -> None:
    import dummyindex.context.domains.gc.delete as module

    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature")
    _commit_all(context_dir.parent)

    def refuse(*_args: object) -> bool:
        raise OSError("read-only ledger")

    monkeypatch.setattr(module, "drop_entries", refuse)
    result = delete_workspace(
        context_dir, kind=CandidateKind.PROPOSAL, slug="live-feature"
    )

    assert result.deleted is True
    assert not workspace.exists()
    assert "read-only ledger" in (result.reason or "")


# --- auto=True: no confirmation, so only what git restores byte for byte


def _auto(context_dir: Path, slug: str = "live-feature", **kwargs):
    kwargs.setdefault("kind", CandidateKind.PROPOSAL)
    if "path" not in kwargs:
        kwargs["slug"] = slug
    return delete_workspace(context_dir, auto=True, **kwargs)


def _committed(tmp_path: Path, **kwargs) -> tuple[Path, Path]:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature", **kwargs)
    _commit_all(context_dir.parent)
    return context_dir, workspace


@pytest.mark.unit
def test_auto_deletes_committed_clean_and_the_restore_command_works(
    tmp_path: Path,
) -> None:
    context_dir, workspace = _committed(tmp_path)
    before = (workspace / "checklist.md").read_bytes()

    result = _auto(context_dir)

    assert result.deleted is True
    assert not workspace.exists()
    command = (result.restore_command or "").split()
    assert command[:2] == ["git", "restore"]
    assert command[-1] == ".context/proposals/live-feature"
    _git(context_dir.parent, *command[1:])
    assert (workspace / "checklist.md").read_bytes() == before


def _untracked_file(repo: Path, workspace: Path) -> None:
    (workspace / "scratch.md").write_text("new\n", encoding="utf-8")


def _ignored_file(repo: Path, workspace: Path) -> None:
    (repo / ".git" / "info" / "exclude").write_text("*.log\n", encoding="utf-8")
    (workspace / "run.log").write_text("only copy\n", encoding="utf-8")


def _modified(repo: Path, workspace: Path) -> None:
    (workspace / "checklist.md").write_text(_CHECKLIST_DONE + "x\n", encoding="utf-8")


def _staged(repo: Path, workspace: Path) -> None:
    _untracked_file(repo, workspace)
    _git(repo, "add", "-A")


def _hidden_edit(repo: Path, workspace: Path) -> None:
    rel = (workspace / "checklist.md").relative_to(repo).as_posix()
    _git(repo, "update-index", "--assume-unchanged", rel)
    _modified(repo, workspace)


@pytest.mark.unit
@pytest.mark.parametrize(
    "dirty", [_untracked_file, _ignored_file, _modified, _staged, _hidden_edit]
)
def test_auto_refuses_what_git_cannot_restore(tmp_path: Path, dirty) -> None:
    context_dir, workspace = _committed(tmp_path)
    dirty(context_dir.parent, workspace)

    with pytest.raises(GcTargetError, match="not committed and clean"):
        _auto(context_dir)

    assert workspace.is_dir()


@pytest.mark.unit
def test_auto_refuses_an_uncommitted_workspace(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature")

    with pytest.raises(GcTargetError, match="not committed and clean"):
        _auto(context_dir)

    assert workspace.is_dir()


@pytest.mark.unit
def test_auto_refuses_off_git(tmp_path: Path) -> None:
    context_dir = tmp_path / ".context"
    workspace = _write_proposal(context_dir, "live-feature")

    with pytest.raises(GcTargetError, match="not committed and clean"):
        _auto(context_dir)

    assert workspace.is_dir()


@pytest.mark.unit
@pytest.mark.parametrize(
    "shape", [{"status": "in_progress"}, {"checklist": _CHECKLIST_PARTIAL}]
)
def test_auto_refuses_unfinished_proposal(tmp_path: Path, shape: dict) -> None:
    context_dir, workspace = _committed(tmp_path, **shape)

    with pytest.raises(GcTargetError):
        _auto(context_dir)

    assert workspace.is_dir()


_CONFLICTED = (
    '<<<<<<< ours\n{"status": "in_progress"}\n=======\n'
    '{"status": "done"}\n>>>>>>> theirs\n'
)


@pytest.mark.unit
@pytest.mark.parametrize(
    "payload",
    [
        '\ufeff{"status": "in_progress"}\n',
        _CONFLICTED,
        "{not json\n",
        '["in_progress"]\n',
    ],
    ids=["bom", "conflict", "bad-json", "not-an-object"],
)
def test_auto_refuses_a_proposal_json_it_cannot_read(
    tmp_path: Path, payload: str
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature")
    (workspace / "proposal.json").write_text(payload, encoding="utf-8")
    _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError, match="in-flight"):
        _auto(context_dir)

    assert workspace.is_dir()


@pytest.mark.unit
@pytest.mark.parametrize(
    "checklist",
    [
        b"* [ ] open\n",
        b"+ [ ] open\n",
        b"  * [ ] open\n",
        b"\xef\xbb\xbf- [ ] open\n",
        b"- [x] done\n\xff\n",
        b"- [ ] open <!-- deferred: never closed\n",
    ],
    ids=["star", "plus", "indented-star", "bom", "not-utf8", "unclosed-defer"],
)
def test_auto_refuses_an_open_box_on_any_bullet(
    tmp_path: Path, checklist: bytes
) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "live-feature")
    (workspace / "checklist.md").write_bytes(checklist)
    _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError, match="checklist partial"):
        _auto(context_dir)

    assert workspace.is_dir()


@pytest.mark.unit
def test_auto_ignores_a_deferred_box_on_any_bullet(tmp_path: Path) -> None:
    context_dir, workspace = _committed(
        tmp_path,
        checklist="* [x] done\n* [ ] later <!-- deferred: needs a prod key -->\n",
    )

    assert _auto(context_dir).deleted is True


def _nested_repo(workspace: Path) -> None:
    (workspace / "sub").mkdir()
    _git(workspace / "sub", "init", "-q")


def _empty_git_dir(workspace: Path) -> None:
    (workspace / ".git").mkdir()


def _git_file(workspace: Path) -> None:
    (workspace / ".git").write_text("gitdir: ../elsewhere\n", encoding="utf-8")


@pytest.mark.unit
@pytest.mark.parametrize("plant", [_nested_repo, _empty_git_dir, _git_file])
def test_auto_refuses_a_workspace_that_holds_a_git(tmp_path: Path, plant) -> None:
    context_dir, workspace = _committed(tmp_path)
    plant(workspace)

    with pytest.raises(GcTargetError, match=r"\.git") as refused:
        _auto(context_dir)

    assert "--yes" not in str(refused.value)
    assert workspace.is_dir()


@pytest.mark.unit
@pytest.mark.parametrize(
    "shortcut", [{"force_partial": True}, {"allow_untracked": True}]
)
def test_auto_takes_no_override(tmp_path: Path, shortcut: dict) -> None:
    context_dir, workspace = _committed(tmp_path)

    with pytest.raises(GcTargetError, match="--auto"):
        _auto(context_dir, **shortcut)

    assert workspace.is_dir()


@pytest.mark.unit
@pytest.mark.parametrize(
    "rel", ["proposals", "proposals/_archive", "proposals/live-feature/sub"]
)
def test_auto_deletes_only_one_whole_workspace(tmp_path: Path, rel: str) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "live-feature")
    for nested in ("_archive/old", "live-feature/sub"):
        folder = context_dir / "proposals" / nested
        folder.mkdir(parents=True)
        (folder / "proposal.json").write_text("{}\n", encoding="utf-8")
    _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError):
        _auto(context_dir, path=str(context_dir / rel))

    assert (context_dir / rel).is_dir()


@pytest.mark.unit
def test_auto_deletes_an_archived_child(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    old = _write_proposal(context_dir, "_archive/old")
    _commit_all(context_dir.parent)

    assert _auto(context_dir, path=str(old)).deleted is True
    assert not old.exists()


@pytest.mark.unit
def test_auto_still_needs_the_closeout_receipt(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)
    workspace = _write_proposal(context_dir, "material-work")
    (workspace / "notes.md").write_text("Real design notes.\n", encoding="utf-8")
    _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError, match="closeout receipt required"):
        _auto(context_dir, "material-work")

    assert workspace.is_dir()


@pytest.mark.unit
@pytest.mark.parametrize(
    "mode", [{"auto": True}, {"dry_run": True}, {}], ids=["auto", "dry-run", "yes"]
)
def test_a_proposals_dir_linked_outside_is_refused(tmp_path: Path, mode: dict) -> None:
    context_dir = _init_repo(tmp_path)
    outside = tmp_path / "elsewhere"
    link = context_dir / "proposals"
    link.rename(outside)
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError as exc:
        if getattr(exc, "winerror", None) != 1314:
            raise
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(outside)],
            check=True,
            capture_output=True,
        )
    workspace = _write_proposal(context_dir, "live-feature")
    # Tracked content once reached relative_to and raised its raw error.
    if not mode:
        _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError, match="outside .context") as refused:
        delete_workspace(
            context_dir, kind=CandidateKind.PROPOSAL, slug="live-feature", **mode
        )

    assert "--yes" not in str(refused.value)
    assert workspace.is_dir()


@pytest.mark.unit
@pytest.mark.parametrize("package", ["", "pkg"], ids=["repo-root", "monorepo"])
def test_dry_run_lists_only_what_git_cannot_restore(
    tmp_path: Path, package: str
) -> None:
    repo = _init_repo(tmp_path).parent
    context_dir = repo / package / ".context"
    workspace = _write_proposal(context_dir, "live-feature")
    _commit_all(repo)

    def dry_run() -> tuple[str, ...]:
        return delete_workspace(
            context_dir,
            kind=CandidateKind.PROPOSAL,
            slug="live-feature",
            dry_run=True,
        ).unrecoverable

    assert dry_run() == ()
    (repo / ".git" / "info" / "exclude").write_text("audit.json\n", encoding="utf-8")
    _modified(repo, workspace)
    for name in ("audit.json", "description.md"):
        (workspace / name).write_text("x\n", encoding="utf-8")

    rel = ".context/proposals/live-feature"
    names = ("audit.json", "checklist.md", "description.md")
    assert dry_run() == tuple(f"{rel}/{name}" for name in names)

    # A nested .git is one row, ignored by every git command.
    (workspace / ".git").mkdir()
    (workspace / ".git" / "HEAD").write_text("x\n", encoding="utf-8")
    root = (repo / package).resolve()
    assert f"{rel}/.git" in unrecoverable_files(root, workspace.resolve())


@pytest.mark.unit
def test_an_unlistable_target_is_named_not_crashed_on(tmp_path: Path) -> None:
    context_dir = _init_repo(tmp_path)

    assert unrecoverable_files(context_dir.parent, tmp_path.resolve()) == (
        str(tmp_path.resolve()),
    )


@pytest.mark.unit
def test_a_guard_error_without_a_message_still_blocks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    context_dir, workspace = _committed(tmp_path)

    def fail(*args, **kwargs):
        raise OSError

    monkeypatch.setattr(gc_delete, "retirement_block", fail)

    with pytest.raises(GcTargetError, match="OSError"):
        _auto(context_dir)

    assert workspace.is_dir()


def _run_hint(context_dir: Path, message: str):
    """Delete with the flags the refusal told the user to pass."""
    flags = message.split("then use ", 1)[1].split()
    assert flags[0] == "--yes"
    return delete_workspace(
        context_dir,
        kind=CandidateKind.PROPOSAL,
        slug="live-feature",
        force_partial="--force-partial" in flags,
        allow_untracked="--allow-untracked" in flags,
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("shape", "committed"),
    [
        ({"status": "in_progress"}, True),
        ({"status": "in_progress"}, False),
        ({"checklist": _CHECKLIST_PARTIAL}, True),
        ({"checklist": _CHECKLIST_PARTIAL}, False),
        ({}, False),
    ],
)
def test_auto_refusal_names_the_flags_that_delete(
    tmp_path: Path, shape: dict, committed: bool
) -> None:
    context_dir = _init_repo(tmp_path)
    _write_proposal(context_dir, "live-feature", **shape)
    if committed:
        _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError) as refused:
        _auto(context_dir)

    message = str(refused.value)
    assert "force_partial" not in message
    assert ("--allow-untracked" in message) is not committed
    assert _run_hint(context_dir, message).deleted is True


@pytest.mark.unit
def test_in_flight_refusal_names_no_yes_without_a_receipt(tmp_path: Path) -> None:
    context_dir, workspace = _committed(tmp_path, status="in_progress")
    (workspace / "notes.md").write_text("Real design notes.\n", encoding="utf-8")
    _commit_all(context_dir.parent)

    with pytest.raises(GcTargetError, match="closeout receipt required") as refused:
        _auto(context_dir)

    assert "--yes" not in str(refused.value)


@pytest.mark.unit
def test_auto_refusal_suggests_yes_only_for_the_git_reason(tmp_path: Path) -> None:
    context_dir, workspace = _committed(tmp_path)
    _modified(context_dir.parent, workspace)
    with pytest.raises(GcTargetError, match="use --yes"):
        _auto(context_dir)

    # Uncommitted material also lacks a receipt, so --yes cannot pass either.
    (workspace / "notes.md").write_text("Real design notes.\n", encoding="utf-8")
    with pytest.raises(GcTargetError) as unreviewed:
        _auto(context_dir)
    assert "--yes" not in str(unreviewed.value)

    _commit_all(context_dir.parent)
    with pytest.raises(GcTargetError) as refused:
        _auto(context_dir)

    assert "closeout receipt required" in str(refused.value)
    assert "--yes" not in str(refused.value)


# --- every delete path takes one whole workspace


def _junction(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError as exc:
        if getattr(exc, "winerror", None) != 1314:
            raise
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            check=True,
            capture_output=True,
        )


def _tree(tmp_path: Path) -> Path:
    """Both kind roots with committed workspaces, a container and a nested dir."""
    context_dir = _init_repo(tmp_path)
    for slug in ("live-feature", "_archive/old"):
        _write_proposal(context_dir, slug)
    (context_dir / "proposals" / "live-feature" / "sub").mkdir()
    (context_dir / "audits" / "done-audit").mkdir()
    (context_dir / "audits" / "done-audit" / "audit.json").write_text(
        "{}\n", encoding="utf-8"
    )
    (context_dir / "proposals" / "note.md").write_text("n\n", encoding="utf-8")
    _commit_all(context_dir.parent)
    return context_dir


def _entries(context_dir: Path) -> list[str]:
    names = (p.relative_to(context_dir).as_posix() for p in context_dir.rglob("*"))
    return sorted(n for n in names if not n.startswith("cache"))  # the writer lock


@pytest.mark.unit
@pytest.mark.parametrize("auto", [False, True])
@pytest.mark.parametrize(
    ("kind", "rel"),
    [
        (CandidateKind.PROPOSAL, "proposals"),
        (CandidateKind.AUDIT, "audits"),
        (CandidateKind.PROPOSAL, "proposals/live-feature/.."),
        (CandidateKind.PROPOSAL, "proposals/_archive"),
        (CandidateKind.PROPOSAL, "proposals/live-feature/sub"),
        (CandidateKind.PROPOSAL, "proposals/note.md"),
        (CandidateKind.PROPOSAL, "."),
        (CandidateKind.PROPOSAL, ".."),
        (CandidateKind.PROPOSAL, "proposals/.."),
        (CandidateKind.AUDIT, "audits/../.."),
        (CandidateKind.PROPOSAL, "audits"),
    ],
)
def test_delete_refuses_more_or_less_than_one_workspace(
    tmp_path: Path, kind: CandidateKind, rel: str, auto: bool
) -> None:
    context_dir = _tree(tmp_path)
    before = _entries(context_dir)

    with pytest.raises(
        (GcTargetError, GcPathError), match="whole workspace|resolves outside"
    ):
        delete_workspace(context_dir, kind=kind, path=str(context_dir / rel), auto=auto)

    assert _entries(context_dir) == before


@pytest.mark.unit
@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize("kind", [CandidateKind.PROPOSAL, CandidateKind.AUDIT])
def test_delete_refuses_an_empty_kind_root(
    tmp_path: Path, kind: CandidateKind, dry_run: bool
) -> None:
    context_dir = _init_repo(tmp_path)
    root = context_dir / f"{kind.value}s"

    with pytest.raises(GcTargetError, match="whole workspace"):
        delete_workspace(context_dir, kind=kind, path=str(root), dry_run=dry_run)

    assert root.is_dir()


@pytest.mark.unit
@pytest.mark.parametrize("points_at", [".", "live-feature"])
def test_delete_refuses_a_link_to_the_root_or_a_sibling(
    tmp_path: Path, points_at: str
) -> None:
    context_dir = _tree(tmp_path)
    link = context_dir / "proposals" / "alias"
    _junction(link, context_dir / "proposals" / points_at)

    with pytest.raises(GcTargetError, match="whole workspace"):
        delete_workspace(context_dir, kind=CandidateKind.PROPOSAL, path=str(link))

    assert link.exists()
    assert (context_dir / "proposals" / "live-feature" / "checklist.md").is_file()
