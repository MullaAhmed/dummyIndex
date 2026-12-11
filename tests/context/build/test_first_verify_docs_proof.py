"""The first verify of a feature with no basis must prove its docs changed since the anchor."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.build.reconcile import VerifyStatus, verify_feature


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(root), check=True, capture_output=True, text=True
    ).stdout


def _repo(tmp_path: Path, anchor: str | None = None) -> tuple[Path, Path, str]:
    """Committed auth.py and features/auth (feature.json + spec.md); anchored at HEAD.

    ``anchor`` overrides ``meta.indexed_commit`` (use a missing sha to test fallback).
    """
    root = tmp_path
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t.t")
    _git(root, "config", "user.name", "t")
    (root / "auth.py").write_bytes(b"def login(): return True\n")
    fdir = root / ".context" / "features" / "auth"
    fdir.mkdir(parents=True)
    (fdir / "feature.json").write_text(
        json.dumps({"schema_version": 1, "feature_id": "auth", "files": ["auth.py"]}),
        encoding="utf-8",
    )
    (fdir / "spec.md").write_bytes(b"# auth\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    head = _git(root, "rev-parse", "HEAD").strip()
    ctx = root / ".context"
    (ctx / "meta.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "dummyindex_version": "0.28.0",
                "created_at": "2026-01-01T00:00:00+00:00",
                "updated_at": "2026-01-01T00:00:00+00:00",
                "root": str(root),
                "indexed_commit": anchor or head,
            }
        ),
        encoding="utf-8",
    )
    return root, ctx, head


@pytest.mark.integration
def test_first_verify_refused_when_docs_and_anchor_unchanged(tmp_path: Path) -> None:
    root, ctx, _ = _repo(tmp_path)
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    result = verify_feature(ctx, root, "auth")
    assert result.status == VerifyStatus.DOCS_UNCHANGED
    assert "auth.py" in result.drifted_paths
    assert not (ctx / "features" / "auth" / "basis.json").exists()


@pytest.mark.integration
def test_first_verify_passes_when_docs_changed_since_anchor(tmp_path: Path) -> None:
    root, ctx, _ = _repo(tmp_path)
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    (ctx / "features" / "auth" / "spec.md").write_bytes(b"# auth\n\nnew flow\n")
    result = verify_feature(ctx, root, "auth")
    assert result.status == VerifyStatus.VERIFIED
    assert result.warning is None
    assert (ctx / "features" / "auth" / "basis.json").is_file()


@pytest.mark.integration
def test_first_verify_with_missing_anchor_warns_and_passes(tmp_path: Path) -> None:
    root, ctx, _ = _repo(tmp_path, anchor="0" * 40)
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    result = verify_feature(ctx, root, "auth")
    assert result.status == VerifyStatus.VERIFIED
    assert result.warning is not None
    assert "anchor" in result.warning
