"""Drift scanner over the per-feature v2 basis, the core-doc mtime rule and unreadable records."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from dummyindex.context.build.doc_basis import (
    FeatureBasis,
    basis_sha,
    snapshot_docs,
    write_basis,
)
from dummyindex.context.build.reconcile import VerifyStatus, verify_feature
from dummyindex.context.domains.drift_acks import append_ack
from dummyindex.context.drift import (
    DriftRow,
    compute_badge,
    compute_drift,
    render_drift_summary,
)


def _touch(path: Path, *, mtime: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text("# placeholder\n", encoding="utf-8")
    os.utime(path, (mtime, mtime))


def _make_feature(root: Path, fid: str, files: list[str], docs: tuple[str, ...]) -> Path:
    fdir = root / ".context" / "features" / fid
    fdir.mkdir(parents=True, exist_ok=True)
    (fdir / "feature.json").write_text(
        json.dumps({"schema_version": 1, "feature_id": fid, "files": files}),
        encoding="utf-8",
    )
    for name in docs:
        (fdir / name).write_text(f"# {fid} {name}\n", encoding="utf-8")
    return fdir


def _src(root: Path, data: bytes = b"def f(): return 1\n") -> Path:
    src = root / "app" / "service.py"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_bytes(data)
    os.utime(src, (2000.0, 2000.0))
    return src


@pytest.mark.integration
def test_matching_v2_basis_gives_no_row_despite_newer_source(tmp_path: Path) -> None:
    src = _src(tmp_path)
    fdir = _make_feature(tmp_path, "svc", ["app/service.py"], ("spec.md",))
    _touch(fdir / "spec.md", mtime=500.0)
    write_basis(
        fdir,
        FeatureBasis("svc", {"app/service.py": basis_sha(src.read_bytes())}, snapshot_docs(fdir)),
    )
    assert not compute_drift(tmp_path).has_drift


@pytest.mark.integration
def test_differing_v2_basis_gives_row_until_verified(tmp_path: Path) -> None:
    _src(tmp_path)
    fdir = _make_feature(tmp_path, "svc", ["app/service.py"], ("spec.md",))
    write_basis(fdir, FeatureBasis("svc", {"app/service.py": "0" * 40}, snapshot_docs(fdir)))
    assert compute_drift(tmp_path).rows == (
        DriftRow(rel_path="app/service.py", feature_id="svc"),
    )

    # Docs must change for a verify to rewrite a basis that already exists.
    (tmp_path / ".context" / "features" / "svc" / "spec.md").write_text("v2\n", encoding="utf-8")
    result = verify_feature(tmp_path / ".context", tmp_path, "svc")
    assert result.status == VerifyStatus.VERIFIED
    assert not compute_drift(tmp_path).rows


@pytest.mark.integration
def test_owned_file_missing_from_v2_basis_gives_row(tmp_path: Path) -> None:
    src = _src(tmp_path)
    fdir = _make_feature(tmp_path, "svc", ["app/service.py"], ("spec.md",))
    write_basis(fdir, FeatureBasis("svc", {}, snapshot_docs(fdir)))
    assert compute_drift(tmp_path).rows == (
        DriftRow(rel_path="app/service.py", feature_id="svc"),
    )
    assert src.exists()


@pytest.mark.integration
def test_no_basis_one_stale_core_doc_of_three_still_drifts(tmp_path: Path) -> None:
    src = _src(tmp_path)
    fdir = _make_feature(
        tmp_path, "svc", ["app/service.py"], ("spec.md", "plan.md", "concerns.md")
    )
    _touch(fdir / "spec.md", mtime=200.0)
    _touch(fdir / "plan.md", mtime=1000.0)
    _touch(fdir / "concerns.md", mtime=1000.0)
    os.utime(src, (500.0, 500.0))
    assert len(compute_drift(tmp_path).rows) == 1

    _touch(fdir / "spec.md", mtime=1000.0)
    assert not compute_drift(tmp_path).has_drift


@pytest.mark.integration
def test_no_basis_only_legacy_doc_uses_legacy_fallback(tmp_path: Path) -> None:
    src = _src(tmp_path)
    fdir = _make_feature(tmp_path, "svc", ["app/service.py"], ("architecture.md",))
    _touch(fdir / "architecture.md", mtime=1000.0)
    os.utime(src, (500.0, 500.0))
    assert not compute_drift(tmp_path).has_drift


@pytest.mark.integration
def test_corrupt_feature_json_is_reported_not_silent(tmp_path: Path) -> None:
    _src(tmp_path)
    _make_feature(tmp_path, "svc", ["app/service.py"], ("spec.md",))
    bad = tmp_path / ".context" / "features" / "bad"
    bad.mkdir(parents=True)
    (bad / "feature.json").write_text("{", encoding="utf-8")

    report = compute_drift(tmp_path)
    assert "features/bad/feature.json" in report.unreadable_feature_records
    assert report.has_drift
    assert "### Unreadable feature records" in render_drift_summary(report)
    assert compute_badge(report) != "[ctx ✓]"


@pytest.mark.integration
def test_drift_summary_names_per_feature_stamp_and_ack(tmp_path: Path) -> None:
    _src(tmp_path)
    _make_feature(tmp_path, "svc", ["app/service.py"], ("architecture.md",))
    _touch(tmp_path / ".context" / "features" / "svc" / "architecture.md", mtime=500.0)
    report = compute_drift(tmp_path)
    assert report.rows
    out = render_drift_summary(report)
    assert "reconcile-stamp --feature" in out
    assert "drift-ack --feature <id> --path <file>" in out
    assert "Drift clears naturally" not in out


@pytest.mark.integration
def test_ack_still_suppresses_no_basis_row(tmp_path: Path) -> None:
    src = _src(tmp_path)
    _make_feature(tmp_path, "svc", ["app/service.py"], ("architecture.md",))
    append_ack(
        tmp_path / ".context",
        feature_id="svc",
        path="app/service.py",
        acked_sha=basis_sha(src.read_bytes()),
    )
    assert not compute_drift(tmp_path).rows
