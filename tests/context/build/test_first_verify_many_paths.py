"""A big feature must not overflow the command line when git looks up its source change."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from dummyindex.context.build import reconcile
from dummyindex.context.build.doc_basis import snapshot_files


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(root), check=True, capture_output=True, text=True
    ).stdout


def _commit_all(root: Path, message: str) -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)
    return _git(root, "rev-parse", "HEAD").strip()


@pytest.mark.integration
def test_latest_change_found_past_the_windows_command_line_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t.t")
    _git(tmp_path, "config", "user.name", "t")
    # 330 paths of about 110 characters: more than the 32767 Windows allows.
    rels = [f"{i:03d}{'x' * 100}.py" for i in range(330)]
    for rel in rels:
        (tmp_path / rel).write_bytes(b"v1\n")
    anchor = _commit_all(tmp_path, "v1")
    for rel in rels:
        (tmp_path / rel).write_bytes(b"v2\n")
    _commit_all(tmp_path, "v2")
    (tmp_path / rels[-1]).write_bytes(b"v3\n")
    latest = _commit_all(tmp_path, "v3 of the last path")
    current = snapshot_files(tmp_path, rels)
    # Nothing is uncommitted; skip one `git show` per path.
    monkeypatch.setattr(reconcile, "_sha_at", lambda root, commit, rel: current[rel])

    parent = _git(tmp_path, "rev-parse", f"{latest}^").strip()
    assert reconcile._doc_proof_base(tmp_path, anchor, rels, current) == parent
