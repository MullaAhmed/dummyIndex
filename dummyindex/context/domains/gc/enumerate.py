"""Enumerate the generated-doc workspaces the hygiene sweep may retire.

Walks only the immediate children of ``proposals_root`` and ``audits_root``,
returning one :class:`Candidate` per workspace dir with structure and git facts
only (no verdict; ``classify`` fills ``signals``). Equipment items that a finished
task orphaned or the baseline no longer produces come back as
``EQUIPMENT``. A ``features/<id>/council/`` dir that holds drafts or critiques
comes back as ``COUNCIL``. ``_``-prefixed sentinel containers and dot-dirs are skipped,
except that ``_archive``'s children surface as :class:`CandidateKind.ARCHIVED`. GC never reaches ``.context/session-memory``.
"""

from __future__ import annotations

import json
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path

from ..audit.workspace import audits_root
from ..proposals.store import proposals_root
from .constants import ARCHIVE_SENTINEL
from .enums import CandidateKind
from .equipment import enumerate_equipment_candidates
from .models import Candidate


def enumerate_candidates(
    context_dir: Path,
    *,
    today: date | None = None,
) -> tuple[Candidate, ...]:
    """Return every generated-doc workspace under ``proposals/`` + ``audits/``.

    Sorted by ``(kind, slug)`` for a deterministic report. ``today`` (default
    :func:`date.today`) is the ``age_days`` reference, injectable for tests.
    """
    reference = today or date.today()
    repo_root = context_dir.parent

    candidates: list[Candidate] = []
    candidates.extend(
        _walk_proposals(proposals_root(context_dir), repo_root, reference)
    )
    candidates.extend(_walk_audits(audits_root(context_dir), repo_root, reference))
    candidates.extend(enumerate_equipment_candidates(context_dir))
    candidates.extend(_walk_council(context_dir / "features", repo_root, reference))

    return tuple(sorted(candidates, key=lambda c: (c.kind.value, c.slug)))


def _walk_proposals(root: Path, repo_root: Path, today: date) -> list[Candidate]:
    """Candidates under ``proposals/`` — normal slugs + ``_archive`` children."""
    out: list[Candidate] = []
    for child in _child_dirs(root):
        name = child.name
        if name == ARCHIVE_SENTINEL:
            out.extend(_walk_archive(child, repo_root, today))
            continue
        if _is_sentinel(name):
            continue
        out.append(
            _make_candidate(
                child,
                repo_root,
                kind=CandidateKind.PROPOSAL,
                rel_path=f"proposals/{name}",
                status=_read_status(child),
                today=today,
            )
        )
    return out


def _walk_archive(archive_dir: Path, repo_root: Path, today: date) -> list[Candidate]:
    """Surface each child of ``proposals/_archive/`` as an ARCHIVED candidate."""
    out: list[Candidate] = []
    for child in _child_dirs(archive_dir):
        name = child.name
        if _is_sentinel(name):
            continue
        out.append(
            _make_candidate(
                child,
                repo_root,
                kind=CandidateKind.ARCHIVED,
                rel_path=f"proposals/{ARCHIVE_SENTINEL}/{name}",
                status=None,
                today=today,
            )
        )
    return out


def _walk_audits(root: Path, repo_root: Path, today: date) -> list[Candidate]:
    """Candidates under ``audits/`` — normal slugs only (no ``status``)."""
    out: list[Candidate] = []
    for child in _child_dirs(root):
        name = child.name
        if _is_sentinel(name):
            continue
        out.append(
            _make_candidate(
                child,
                repo_root,
                kind=CandidateKind.AUDIT,
                rel_path=f"audits/{name}",
                status=None,
                today=today,
            )
        )
    return out


def council_files(directory: Path) -> tuple[int, int]:
    """``(count, bytes)`` of the draft/critique ``*.md`` files in a council dir.

    ``_council-log.json`` is gitignored live state, so it never counts.
    """
    sizes = [
        entry.stat().st_size
        for entry in directory.iterdir()
        if entry.is_file() and entry.suffix == ".md"
    ]
    return len(sizes), sum(sizes)


def _walk_council(features_root: Path, repo_root: Path, today: date) -> list[Candidate]:
    """One COUNCIL candidate per ``features/<id>/council/`` that holds markdown."""
    out: list[Candidate] = []
    for feature in _child_dirs(features_root):
        council = feature / "council"
        if _is_sentinel(feature.name) or not council.is_dir():
            continue
        if not council_files(council)[0]:
            continue
        out.append(
            _make_candidate(
                council,
                repo_root,
                kind=CandidateKind.COUNCIL,
                rel_path=f"features/{feature.name}/council",
                status=None,
                today=today,
                slug=feature.name,
            )
        )
    return out


def _child_dirs(root: Path) -> list[Path]:
    """Immediate child directories of ``root`` (empty if ``root`` is absent)."""
    if not root.is_dir():
        return []
    return [entry for entry in root.iterdir() if entry.is_dir()]


def _is_sentinel(name: str) -> bool:
    """Whether ``name`` is a skip-this entry: leading-``_`` or a dot-dir."""
    return name.startswith("_") or name.startswith(".")


def _make_candidate(
    workspace: Path,
    repo_root: Path,
    *,
    kind: CandidateKind,
    rel_path: str,
    status: str | None,
    today: date,
    slug: str | None = None,
) -> Candidate:
    """Build one :class:`Candidate` with its git ``tracked`` / ``age_days`` facts."""
    tracked = _is_tracked(repo_root, rel_path)
    return Candidate(
        kind=kind,
        slug=slug or workspace.name,
        rel_path=rel_path,
        status=status,
        signals=(),  # the sibling `classify` step fills signals later.
        tracked=tracked,
        age_days=_age_days(repo_root, rel_path, today) if tracked else None,
    )


def _read_status(workspace: Path) -> str | None:
    """Read the ``status`` field from ``proposal.json`` (None if unreadable)."""
    path = workspace / "proposal.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    value = payload.get("status")
    return str(value) if value is not None else None


def _is_tracked(repo_root: Path, rel: str) -> bool:
    """Whether ``rel`` (under ``.context/``) is git-tracked.

    ``git ls-files --error-unmatch`` exits 0 iff the path is tracked. When git
    is absent the workspace is treated as ``tracked=True`` so an off-git repo
    never makes every doc look "unrecoverable" on delete.
    """
    rel_to_repo = f".context/{rel}"
    out = _run_git(repo_root, "ls-files", "--error-unmatch", rel_to_repo)
    if out is None:
        # None means git is missing, no repo, or the path is untracked; re-probe
        # to tell off-git (tracked) from untracked.
        if _run_git(repo_root, "rev-parse", "--git-dir") is None:
            return True  # off-git: never look unrecoverable.
        return False  # in a repo, but the path is untracked.
    return True


def _age_days(repo_root: Path, rel: str, today: date) -> int | None:
    """Days since ``rel``'s last git commit, or ``None`` off-git / untracked.

    Uses ``git log -1 --format=%ct`` (the commit timestamp) only — never the
    filesystem mtime, which a fresh clone resets to checkout time.
    """
    rel_to_repo = f".context/{rel}"
    out = _run_git(repo_root, "log", "-1", "--format=%ct", "--", rel_to_repo)
    if out is None:
        return None
    text = out.strip()
    if not text:
        return None
    try:
        commit_ts = int(text)
    except ValueError:
        return None
    commit_date = datetime.fromtimestamp(commit_ts, tz=timezone.utc).date()
    return (today - commit_date).days


def _run_git(repo_root: Path, *args: str) -> str | None:
    """Run ``git -C <repo_root> <args>`` → stdout, or ``None`` on any failure.

    Mirrors ``build/git_delta.py:_run_git`` (never ``CalledProcessError``) but
    stays local so ``enumerate`` doesn't couple to the build-lifecycle module.
    """
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo_root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except (FileNotFoundError, OSError):
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout
