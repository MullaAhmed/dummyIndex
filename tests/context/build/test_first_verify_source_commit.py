"""A first verify needs a core doc changed with or after the last source change."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.build.reconcile import (
    VerifyResult,
    VerifyStatus,
    verify_feature,
)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(root), check=True, capture_output=True, text=True
    ).stdout


def _commit(root: Path, rel: str, data: bytes) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    _git(root, "add", "--", rel)
    _git(root, "commit", "-qm", rel)


def _repo(root: Path, *docs: str) -> Path:
    """Feature ``auth`` owning ``auth.py`` with committed ``docs``; anchored there."""
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t.t")
    _git(root, "config", "user.name", "t")
    (root / "auth.py").write_bytes(b"v1\n")
    ctx = root / ".context"
    fdir = ctx / "features" / "auth"
    fdir.mkdir(parents=True)
    (fdir / "feature.json").write_text(
        json.dumps({"schema_version": 1, "feature_id": "auth", "files": ["auth.py"]}),
        encoding="utf-8",
    )
    for name in docs:
        (fdir / name).write_bytes(b"old\n")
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
    return ctx


_SPEC = ".context/features/auth/spec.md"


def _verify(root: Path) -> VerifyResult:
    return verify_feature(root / ".context", root, "auth")


@pytest.mark.integration
def test_doc_changed_before_the_source_change_refuses(tmp_path: Path) -> None:
    _repo(tmp_path, "spec.md")
    _commit(tmp_path, _SPEC, b"unrelated update\n")
    _commit(tmp_path, "auth.py", b"v2\n")

    result = _verify(tmp_path)

    assert result.status == VerifyStatus.DOCS_UNCHANGED
    assert result.drifted_paths == ("auth.py",)


@pytest.mark.integration
@pytest.mark.parametrize("commit_doc", [True, False])
def test_doc_changed_after_the_source_change_passes(
    tmp_path: Path, commit_doc: bool
) -> None:
    _repo(tmp_path, "spec.md")
    _commit(tmp_path, "auth.py", b"v2\n")
    if commit_doc:
        _commit(tmp_path, _SPEC, b"describes v2\n")
    else:
        (tmp_path / _SPEC).write_bytes(b"describes v2\n")

    result = _verify(tmp_path)

    assert result.status == VerifyStatus.VERIFIED
    assert result.warning is None


@pytest.mark.integration
def test_core_doc_absent_at_the_source_change_passes(tmp_path: Path) -> None:
    _repo(tmp_path, "spec.md")
    _commit(tmp_path, "auth.py", b"v2\n")
    _commit(tmp_path, ".context/features/auth/plan.md", b"written after\n")

    assert _verify(tmp_path).status == VerifyStatus.VERIFIED


@pytest.mark.integration
def test_non_core_doc_is_not_a_proof(tmp_path: Path) -> None:
    _repo(tmp_path, "spec.md", "architecture.md")
    _commit(tmp_path, "auth.py", b"v2\n")
    _commit(tmp_path, ".context/features/auth/architecture.md", b"new\n")

    assert _verify(tmp_path).status == VerifyStatus.DOCS_UNCHANGED


@pytest.mark.integration
def test_legacy_doc_is_the_proof_when_no_core_doc_exists(tmp_path: Path) -> None:
    _repo(tmp_path, "architecture.md")
    _commit(tmp_path, "auth.py", b"v2\n")
    assert _verify(tmp_path).status == VerifyStatus.DOCS_UNCHANGED

    _commit(tmp_path, ".context/features/auth/architecture.md", b"describes v2\n")

    assert _verify(tmp_path).status == VerifyStatus.VERIFIED


@pytest.mark.integration
def test_uncommitted_source_is_compared_with_head(tmp_path: Path) -> None:
    _repo(tmp_path, "spec.md")
    _commit(tmp_path, _SPEC, b"committed before the edit\n")
    (tmp_path / "auth.py").write_bytes(b"v2\n")

    assert _verify(tmp_path).status == VerifyStatus.DOCS_UNCHANGED


@pytest.mark.integration
def test_unfindable_source_change_warns_and_passes(tmp_path: Path) -> None:
    """The anchor is on another branch, so no commit on HEAD shows the difference."""
    ctx = _repo(tmp_path, "spec.md")
    base = _git(tmp_path, "rev-parse", "HEAD").strip()
    _commit(tmp_path, "auth.py", b"v2\n")
    meta = json.loads((ctx / "meta.json").read_text(encoding="utf-8"))
    meta["indexed_commit"] = _git(tmp_path, "rev-parse", "HEAD").strip()
    (ctx / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    _git(tmp_path, "checkout", "-q", base)

    result = _verify(tmp_path)

    assert result.status == VerifyStatus.VERIFIED
    assert result.warning is not None


def _commit_source_and_doc(root: Path) -> None:
    (root / "auth.py").write_bytes(b"v2\n")
    (root / _SPEC).write_bytes(b"describes v2\n")
    _git(root, "add", "--", "auth.py", _SPEC)
    _git(root, "commit", "-qm", "source and doc")


@pytest.mark.integration
def test_doc_in_the_source_commit_passes(tmp_path: Path) -> None:
    _repo(tmp_path, "spec.md")
    _commit_source_and_doc(tmp_path)

    result = _verify(tmp_path)

    assert result.status == VerifyStatus.VERIFIED
    assert result.warning is None


@pytest.mark.integration
def test_doc_in_an_older_source_commit_refuses(tmp_path: Path) -> None:
    _repo(tmp_path, "spec.md")
    _commit_source_and_doc(tmp_path)
    _commit(tmp_path, "auth.py", b"v3\n")

    assert _verify(tmp_path).status == VerifyStatus.DOCS_UNCHANGED


@pytest.mark.integration
def test_root_source_commit_is_compared_with_itself(tmp_path: Path) -> None:
    """The anchor is on unrelated history, so the source commit has no parent."""
    _repo(tmp_path, "spec.md")
    _git(tmp_path, "checkout", "-q", "--orphan", "other")
    (tmp_path / "auth.py").write_bytes(b"v2\n")
    _git(tmp_path, "add", "--", "auth.py", _SPEC)
    _git(tmp_path, "commit", "-qm", "root")

    assert _verify(tmp_path).status == VerifyStatus.DOCS_UNCHANGED
