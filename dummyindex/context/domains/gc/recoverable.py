"""The ``--auto`` guard: delete without asking only what git can restore."""

from __future__ import annotations

import shlex
import subprocess
from collections.abc import Iterator
from pathlib import Path

from ...shared.atomic_io import is_link


def restore_command(
    repo_root: Path, target: Path, *, kept: str | None = None
) -> str | None:
    """The command that brings ``target`` back, or ``None`` when git cannot.

    ``target`` is resolved. It qualifies only when it is inside ``repo_root`` and
    every file under it is committed at HEAD and unchanged. A git failure, or a
    linked ``proposals/``/``audits/`` that leads outside the repo, is ``None``.
    ``kept`` names a file in ``target`` that the caller does not delete.
    """
    try:
        rel = target.relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return None
    sha = _git(repo_root, "rev-parse", "--verify", "HEAD")
    # --ignored: a plain status hides ignored files, which git cannot restore.
    status = _git(
        repo_root,
        "status",
        "--porcelain",
        "-z",
        "--untracked-files=all",
        "--ignored",
        "--",
        rel,
    )
    # A tag other than "H" (assume-unchanged, skip-worktree) can hide an edit.
    index = _git(repo_root, "ls-files", "-v", "-z", "--", rel)
    if sha is None or status is None or not index:
        return None
    # Only an untracked or ignored ``kept`` file is safe from the restore.
    spared = (f"{rel}/{kept}",) if kept else ()
    if any(
        row and not (row[:2] in ("??", "!!") and row[3:].endswith(spared))
        for row in status.split("\0")
    ):
        return None
    if not all(row.startswith("H ") for row in index.split("\0") if row):
        return None
    return f"git restore --source={sha.strip()} -- {shlex.quote(rel)}"


def unrecoverable_files(repo_root: Path, target: Path) -> tuple[str, ...]:
    """Repo-relative files under ``target`` that no commit can bring back.

    ``target`` is resolved. Off-git, that is every file. A target that cannot be
    listed is named whole, since nothing under it is proven restorable.
    """
    root = repo_root.resolve()
    try:
        rel = target.relative_to(root).as_posix()
        entries = list(_walk(target))
    except (OSError, ValueError):
        return (str(target),)
    index = _git(repo_root, "ls-files", "-v", "-z", "--", rel)
    # --relative: match ls-files, which names paths from repo_root, not the top.
    changed = _git(
        repo_root,
        "diff",
        "HEAD",
        "--relative",
        "--name-only",
        "--no-renames",
        "-z",
        "--",
        rel,
    )
    clean: set[str] = set()
    if index is not None and changed is not None:
        tracked = {row[2:] for row in index.split("\0") if row.startswith("H ")}
        clean = tracked - set(changed.split("\0"))
    files = (
        path.relative_to(root).as_posix()
        for path in entries
        if path.name.lower() == ".git" or is_link(path) or not path.is_dir()
    )
    return tuple(name for name in files if name not in clean)


def holds_git(target: Path) -> bool:
    """Whether any ``.git`` is under ``target``; ``git status`` never reports one."""
    return any(path.name.lower() == ".git" for path in _walk(target))


def _walk(folder: Path) -> Iterator[Path]:
    """Every entry under ``folder``; a link or a ``.git`` is never entered."""
    for path in sorted(folder.iterdir()):
        yield path
        if path.name.lower() != ".git" and path.is_dir() and not is_link(path):
            yield from _walk(path)


def _git(repo_root: Path, *args: str) -> str | None:
    """Stdout of a git command; ``None`` when git is missing or the command fails."""
    try:
        completed = subprocess.run(
            ["git", "--literal-pathspecs", "-C", str(repo_root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError:
        return None
    return completed.stdout if completed.returncode == 0 else None
