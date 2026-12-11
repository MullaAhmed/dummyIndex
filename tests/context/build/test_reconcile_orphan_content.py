"""Content drift, owned-only removals, unowned scan and unreadable records.

Each repo is a throwaway git repo under ``tmp_path``. A feature with a committed
``basis.json`` is judged by content, so these tests hold for an orphaned anchor
(``"0" * 40``) and for a real anchor.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.build.doc_basis import (
    FeatureBasis,
    basis_sha,
    snapshot_docs,
    snapshot_files,
    write_basis,
)
from dummyindex.context.build.reconcile import AnchorStatus, compute_reconcile_report
from dummyindex.context.domains.drift_acks import append_ack

ORPHAN = "0" * 40


def _git(path: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(path), check=True, capture_output=True, text=True
    ).stdout


def _feature(context_dir: Path, fid: str, files: list[str]) -> Path:
    fdir = context_dir / "features" / fid
    fdir.mkdir(parents=True, exist_ok=True)
    (fdir / "feature.json").write_text(
        json.dumps({"schema_version": 1, "feature_id": fid, "files": files}),
        encoding="utf-8",
    )
    (fdir / "spec.md").write_text(f"# {fid}\n", encoding="utf-8")
    return fdir


def _repo(tmp_path: Path, anchor: str | None) -> tuple[Path, Path]:
    """Repo with ``auth.py`` and ``db.py`` committed, features ``auth`` and ``db``.

    ``anchor`` is the ``meta.indexed_commit`` value; ``None`` means HEAD.
    """
    root = tmp_path
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    (root / "auth.py").write_bytes(b"def login(): return True\n")
    (root / "db.py").write_bytes(b"def conn(): return 1\n")
    (root / "tmp.py").write_bytes(b"x = 0\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    head = _git(root, "rev-parse", "HEAD").strip()
    context_dir = root / ".context"
    _feature(context_dir, "auth", ["auth.py"])
    _feature(context_dir, "db", ["db.py"])
    meta = {
        "schema_version": 1,
        "dummyindex_version": "0.28.0",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
        "root": str(root),
        "indexed_commit": anchor or head,
    }
    (context_dir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return root, context_dir


def _basis(context_dir: Path, root: Path, fid: str, files: list[str]) -> None:
    fdir = context_dir / "features" / fid
    write_basis(
        fdir,
        FeatureBasis(fid, snapshot_files(root, files), snapshot_docs(fdir)),
    )


@pytest.mark.unit
def test_orphan_anchor_with_basis_for_all_reports_content_drift(tmp_path: Path) -> None:
    root, ctx = _repo(tmp_path, anchor=ORPHAN)
    _basis(ctx, root, "auth", ["auth.py"])
    _basis(ctx, root, "db", ["db.py"])
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    report = compute_reconcile_report(ctx, root)
    assert report.anchor_status == AnchorStatus.CONTENT
    assert report.anchor_broken is False
    assert report.drifted_features == ("auth",)


@pytest.mark.unit
def test_orphan_anchor_with_one_basis_is_missing_from_repo(tmp_path: Path) -> None:
    root, ctx = _repo(tmp_path, anchor=ORPHAN)
    _basis(ctx, root, "db", ["db.py"])
    report = compute_reconcile_report(ctx, root)
    assert report.anchor_status == AnchorStatus.MISSING_FROM_REPO
    assert report.drifted_features == ("auth",)


@pytest.mark.unit
def test_anchored_repo_committed_change_with_new_basis_is_clean(tmp_path: Path) -> None:
    root, ctx = _repo(tmp_path, anchor=None)
    anchor = _git(root, "rev-parse", "HEAD").strip()
    (ctx / "meta.json").write_text(
        json.dumps({"schema_version": 1, "indexed_commit": anchor}), encoding="utf-8"
    )
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    _git(root, "commit", "-qam", "change auth")
    _basis(ctx, root, "auth", ["auth.py"])
    report = compute_reconcile_report(ctx, root)
    assert "auth" not in report.drifted_features


@pytest.mark.unit
def test_committed_change_to_listed_unowned_file_is_unassigned(tmp_path: Path) -> None:
    root, ctx = _repo(tmp_path, anchor=None)
    anchor = _git(root, "rev-parse", "HEAD").strip()
    (ctx / "meta.json").write_text(
        json.dumps({"schema_version": 1, "indexed_commit": anchor}), encoding="utf-8"
    )
    (root / "tmp.py").write_bytes(b"x = 2\n")
    _git(root, "commit", "-qam", "touch tmp")
    (ctx / "map").mkdir(exist_ok=True)
    (ctx / "map" / "files.json").write_text(
        json.dumps({"schema_version": 1, "files": [{"path": "tmp.py"}]}),
        encoding="utf-8",
    )
    report = compute_reconcile_report(ctx, root)
    assert "tmp.py" in report.unassigned_new_files


@pytest.mark.unit
def test_corrupt_feature_json_is_reported_and_drives_has_drift(tmp_path: Path) -> None:
    root, ctx = _repo(tmp_path, anchor=None)
    (ctx / "features" / "db" / "feature.json").write_text("{", encoding="utf-8")
    report = compute_reconcile_report(ctx, root)
    assert "features/db/feature.json" in report.unreadable_feature_records
    assert report.has_drift


@pytest.mark.unit
def test_removed_files_lists_only_owned_paths(tmp_path: Path) -> None:
    root, ctx = _repo(tmp_path, anchor=None)
    (root / "db.py").unlink()
    (root / "tmp.py").unlink()
    report = compute_reconcile_report(ctx, root)
    assert report.removed_files == ("db.py",)


@pytest.mark.unit
def test_ack_clears_content_drift(tmp_path: Path) -> None:
    root, ctx = _repo(tmp_path, anchor=ORPHAN)
    _basis(ctx, root, "auth", ["auth.py"])
    _basis(ctx, root, "db", ["db.py"])
    new = b"def login(): return False\n"
    (root / "auth.py").write_bytes(new)
    append_ack(ctx, feature_id="auth", path="auth.py", acked_sha=basis_sha(new))
    report = compute_reconcile_report(ctx, root)
    assert "auth" not in report.drifted_features
