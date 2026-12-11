"""`"files"` that is not a list makes a feature record unreadable, not a list of characters."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.cli import dispatch


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(root), check=True, capture_output=True, text=True
    ).stdout


def _repo(root: Path, files: object) -> Path:
    """Committed auth.py, feature ``auth`` with ``files`` as given, anchored at HEAD."""
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t.t")
    _git(root, "config", "user.name", "t")
    (root / "auth.py").write_bytes(b"def login(): return True\n")
    ctx = root / ".context"
    fdir = ctx / "features" / "auth"
    fdir.mkdir(parents=True)
    (fdir / "feature.json").write_text(
        json.dumps({"schema_version": 1, "feature_id": "auth", "files": files}),
        encoding="utf-8",
    )
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    meta = {
        "schema_version": 1,
        "dummyindex_version": "0.28.0",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
        "root": str(root),
        "indexed_commit": _git(root, "rev-parse", "HEAD").strip(),
    }
    (ctx / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    _git(root, "commit", "-qm", "change", "auth.py")
    return ctx


@pytest.mark.integration
@pytest.mark.parametrize("files", ["auth.py", {"auth.py": 1}, 3])
def test_non_list_files_is_reported_and_blocks_the_stamp(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], files: object
) -> None:
    ctx = _repo(tmp_path, files)
    before = (ctx / "meta.json").read_bytes()

    assert dispatch(["reconcile", str(tmp_path), "--json"]) == 0
    assert "features/auth/feature.json" in capsys.readouterr().out
    assert dispatch(["plan-update", str(tmp_path)]) == 0
    assert "features/auth/feature.json" in capsys.readouterr().out
    assert dispatch(["reconcile-stamp", str(tmp_path)]) == 1
    assert (ctx / "meta.json").read_bytes() == before
