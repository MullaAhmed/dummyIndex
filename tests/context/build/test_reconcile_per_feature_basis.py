"""Per-feature verify writes the basis; the bare stamp refuses on drift and never writes one."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.build import reconcile
from dummyindex.context.build.doc_basis import basis_sha, read_basis
from dummyindex.context.build.reconcile import (
    VerifyStatus,
    compute_reconcile_report,
    stamp_reconciled,
    verify_feature,
)
from dummyindex.context.domains.drift_acks import append_ack, read_acks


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


def _repo(tmp_path: Path) -> tuple[Path, Path, str]:
    """Committed ``auth.py`` and ``db.py``; features ``auth`` and ``db``; anchored at HEAD."""
    root = tmp_path
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t.t")
    _git(root, "config", "user.name", "t")
    (root / "auth.py").write_bytes(b"def login(): return True\n")
    (root / "db.py").write_bytes(b"def conn(): return 1\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    head = _git(root, "rev-parse", "HEAD").strip()
    context_dir = root / ".context"
    _feature(context_dir, "auth", ["auth.py"])
    _feature(context_dir, "db", ["db.py"])
    _seed_meta(context_dir, head)
    return root, context_dir, head


def _seed_meta(context_dir: Path, indexed_commit: str) -> None:
    context_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "schema_version": 1,
        "dummyindex_version": "0.28.0",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
        "root": str(context_dir.parent),
        "indexed_commit": indexed_commit,
    }
    (context_dir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


def _anchor(context_dir: Path) -> str | None:
    return json.loads((context_dir / "meta.json").read_text(encoding="utf-8")).get(
        "indexed_commit"
    )


def _commit_all(root: Path, msg: str) -> str:
    _git(root, "commit", "-qam", msg)
    return _git(root, "rev-parse", "HEAD").strip()


@pytest.mark.unit
def test_bare_stamp_refuses_while_features_drift(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    (root / "db.py").write_bytes(b"def conn(): return 2\n")
    meta_before = (ctx / "meta.json").read_bytes()

    result = stamp_reconciled(ctx, root)
    assert result.refused is True
    assert result.stamped_commit is None
    assert {"auth", "db"} <= set(result.report.drifted_features)
    assert (ctx / "meta.json").read_bytes() == meta_before


@pytest.mark.unit
def test_verify_one_feature_leaves_the_other_drifted(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    (root / "db.py").write_bytes(b"def conn(): return 2\n")

    result = verify_feature(ctx, root, "auth")
    assert result.status == VerifyStatus.VERIFIED
    raw = json.loads((ctx / "features" / "auth" / "basis.json").read_text("utf-8"))
    assert raw["basis_version"] == 2
    report = compute_reconcile_report(ctx, root)
    assert report.drifted_features == ("db",)


@pytest.mark.unit
def test_second_verify_with_unchanged_docs_refuses_then_ack_clears(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    verify_feature(ctx, root, "auth")
    new = b"def login(): return False\n"
    (root / "auth.py").write_bytes(new)

    refused = verify_feature(ctx, root, "auth")
    assert refused.status == VerifyStatus.DOCS_UNCHANGED
    assert "auth.py" in refused.drifted_paths

    append_ack(ctx, feature_id="auth", path="auth.py", acked_sha=basis_sha(new))
    assert "auth" not in compute_reconcile_report(ctx, root).drifted_features
    assert verify_feature(ctx, root, "auth").status == VerifyStatus.ALREADY_CLEAN


@pytest.mark.unit
def test_changed_spec_verifies_and_drops_acks(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    verify_feature(ctx, root, "auth")
    new = b"def login(): return False\n"
    (root / "auth.py").write_bytes(new)
    append_ack(ctx, feature_id="auth", path="auth.py", acked_sha=basis_sha(new))

    (ctx / "features" / "auth" / "spec.md").write_text("# auth v2\n", encoding="utf-8")
    result = verify_feature(ctx, root, "auth")
    assert result.status == VerifyStatus.VERIFIED
    assert all(a["feature_id"] != "auth" for a in read_acks(ctx))


@pytest.mark.unit
def test_docs_changed_on_clean_feature_rewrites_docs_hash(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    verify_feature(ctx, root, "auth")
    spec = ctx / "features" / "auth" / "spec.md"
    spec.write_text("# auth rewritten\n", encoding="utf-8")

    assert verify_feature(ctx, root, "auth").status == VerifyStatus.VERIFIED
    basis = read_basis(ctx / "features" / "auth")
    assert basis is not None
    assert basis.docs["spec.md"] == basis_sha(spec.read_bytes())


@pytest.mark.unit
def test_unknown_feature_and_pending_marker(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    assert verify_feature(ctx, root, "nope").status == VerifyStatus.UNKNOWN_FEATURE
    (ctx / "features" / "auth" / ".pending-enrichment").write_text("p\n", "utf-8")
    assert verify_feature(ctx, root, "auth").status == VerifyStatus.AWAITING_ENRICHMENT


@pytest.mark.unit
def test_bare_stamp_advances_after_all_features_verified(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    new_head = _commit_all(root, "change auth")
    assert verify_feature(ctx, root, "auth").status == VerifyStatus.VERIFIED
    assert verify_feature(ctx, root, "db").status == VerifyStatus.VERIFIED

    result = stamp_reconciled(ctx, root)
    assert result.refused is False
    assert result.stamped_commit == new_head
    assert _anchor(ctx) == new_head


@pytest.mark.unit
def test_stamp_never_writes_a_basis(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    result = stamp_reconciled(ctx, root)
    assert result.stamped_commit == head
    assert not (ctx / "features" / "auth" / "basis.json").exists()


@pytest.mark.unit
def test_git_drifted_feature_without_basis_verifies_clean(tmp_path: Path) -> None:
    root, ctx, head = _repo(tmp_path)
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    _commit_all(root, "change auth")
    assert "auth" in compute_reconcile_report(ctx, root).drifted_features

    assert verify_feature(ctx, root, "auth").status == VerifyStatus.VERIFIED
    assert "auth" not in compute_reconcile_report(ctx, root).drifted_features


@pytest.mark.unit
def test_manifest_write_failure_keeps_old_anchor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, ctx, head = _repo(tmp_path)

    def _fail(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(reconcile, "write_manifest", _fail)
    result = stamp_reconciled(ctx, root)
    assert result.write_error is not None
    assert result.stamped_commit is None
    assert _anchor(ctx) == head
