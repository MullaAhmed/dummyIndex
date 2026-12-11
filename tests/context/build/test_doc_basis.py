"""Per-feature committed doc basis: hashing, round trip, snapshots, drift."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.build.doc_basis import (
    FeatureBasis,
    basis_sha,
    blob_sha,
    drifted_paths,
    read_basis,
    snapshot_docs,
    snapshot_files,
    write_basis,
)


@pytest.mark.unit
def test_basis_sha_normalizes_crlf_and_matches_blob_sha():
    assert basis_sha(b"a\r\nb\r\n") == basis_sha(b"a\nb\n") == blob_sha(b"a\nb\n")


@pytest.mark.unit
def test_write_then_read_round_trip(tmp_path: Path):
    basis = FeatureBasis(
        feature_id="auth",
        files={"auth.py": "1" * 40},
        docs={"spec.md": "2" * 40},
        verified_commit="abc123",
    )
    write_basis(tmp_path, basis)
    assert read_basis(tmp_path) == basis
    text = (tmp_path / "basis.json").read_text(encoding="utf-8")
    assert text.endswith("\n")
    payload = json.loads(text)
    assert list(payload) == sorted(payload)
    assert payload["basis_version"] == 2


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    [
        None,
        "{",
        "[]",
        json.dumps(
            {
                "basis_version": 1,
                "feature_id": "auth",
                "files": {},
                "docs": {},
                "verified_commit": None,
            }
        ),
        json.dumps(
            {
                "basis_version": 2,
                "feature_id": "auth",
                "files": [],
                "docs": {},
                "verified_commit": None,
            }
        ),
    ],
)
def test_read_basis_returns_none_for_bad_input(tmp_path: Path, content):
    if content is not None:
        (tmp_path / "basis.json").write_text(content, encoding="utf-8")
    assert read_basis(tmp_path) is None


@pytest.mark.unit
def test_snapshot_files_skips_missing_and_outside_root(tmp_path: Path):
    (tmp_path / "auth.py").write_bytes(b"x = 1\n")
    (tmp_path.parent / "x.py").write_bytes(b"y = 2\n")
    snap = snapshot_files(tmp_path, ["auth.py", "missing.py", "../x.py"])
    assert list(snap) == ["auth.py"]
    assert snap["auth.py"] == basis_sha(b"x = 1\n")


@pytest.mark.unit
def test_snapshot_docs_lists_existing_docs_and_flows(tmp_path: Path):
    (tmp_path / "spec.md").write_text("s", encoding="utf-8")
    (tmp_path / "plan.md").write_text("p", encoding="utf-8")
    assert sorted(snapshot_docs(tmp_path)) == ["plan.md", "spec.md"]
    (tmp_path / "flows").mkdir()
    (tmp_path / "flows" / "login.md").write_text("f", encoding="utf-8")
    assert sorted(snapshot_docs(tmp_path)) == [
        "flows/login.md",
        "plan.md",
        "spec.md",
    ]


@pytest.mark.unit
def test_drifted_paths_changed_added_removed_and_acked():
    basis = FeatureBasis("auth", {"a.py": "1", "b.py": "2"}, {})
    assert drifted_paths(basis, {"a.py": "1", "b.py": "2"}) == ()
    assert drifted_paths(basis, {"a.py": "9", "b.py": "2"}) == ("a.py",)
    assert drifted_paths(basis, {"a.py": "1", "b.py": "2", "c.py": "3"}) == ("c.py",)
    assert drifted_paths(basis, {"a.py": "1"}) == ("b.py",)
    assert drifted_paths(basis, {"a.py": "9", "b.py": "2"}, acked=lambda r: r == "a.py") == ()


@pytest.mark.unit
def test_crlf_worktree_rewrite_is_not_drift(tmp_path: Path):
    src = tmp_path / "auth.py"
    src.write_bytes(b"x = 1\n")
    basis = FeatureBasis("auth", snapshot_files(tmp_path, ["auth.py"]), {})
    src.write_bytes(b"x = 1\r\n")
    assert drifted_paths(basis, snapshot_files(tmp_path, ["auth.py"])) == ()
