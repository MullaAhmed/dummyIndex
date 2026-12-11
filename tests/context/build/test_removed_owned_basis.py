"""A deleted, still-owned file yields a drift row that can be acked; a dropped owner does not."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.build.doc_basis import (
    FeatureBasis,
    drifted_paths,
    snapshot_docs,
    snapshot_files,
    write_basis,
)
from dummyindex.context.build.reconcile import (
    VerifyStatus,
    compute_reconcile_report,
    verify_feature,
)
from dummyindex.context.cli import dispatch
from dummyindex.context.drift import DriftRow, compute_drift


@pytest.mark.unit
def test_drifted_paths_ignores_basis_paths_no_longer_owned() -> None:
    basis = FeatureBasis("web", {"web/a.py": "1", "web/gone.py": "2"}, {})
    current = {"web/a.py": "1"}
    assert drifted_paths(basis, current, owned=("web/a.py",)) == ()
    # Without an owned filter the removed path still counts (existing behaviour).
    assert drifted_paths(basis, current) == ("web/gone.py",)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(root), check=True, capture_output=True, text=True
    ).stdout


def _repo(tmp_path: Path, owned: list[str]) -> Path:
    """Repo with web/a.py and web/mod3.py committed; feature ``web`` owns ``owned``; basis set."""
    root = tmp_path
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t.t")
    _git(root, "config", "user.name", "t")
    (root / "web").mkdir()
    (root / "web" / "a.py").write_bytes(b"a = 1\n")
    (root / "web" / "mod3.py").write_bytes(b"m = 3\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    ctx = root / ".context"
    fdir = ctx / "features" / "web"
    fdir.mkdir(parents=True)
    (fdir / "feature.json").write_text(
        json.dumps({"schema_version": 1, "feature_id": "web", "files": owned}),
        encoding="utf-8",
    )
    (fdir / "spec.md").write_text("# web\n", encoding="utf-8")
    write_basis(
        fdir,
        FeatureBasis(
            "web",
            snapshot_files(root, ["web/a.py", "web/mod3.py"]),
            snapshot_docs(fdir),
        ),
    )
    return root


@pytest.mark.integration
def test_deleted_owned_file_yields_row_and_drift_ack_clears_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path, ["web/a.py", "web/mod3.py"])
    ctx = root / ".context"
    (root / "web" / "mod3.py").unlink()

    assert DriftRow("web/mod3.py", "web") in compute_drift(root).rows
    refused = verify_feature(ctx, root, "web")
    assert refused.status == VerifyStatus.DOCS_UNCHANGED
    assert "web/mod3.py" in refused.drifted_paths

    capsys.readouterr()
    assert (
        dispatch(
            [
                "drift-ack",
                str(root),
                "--feature",
                "web",
                "--path",
                "web/mod3.py",
                "--reason",
                "removed",
            ]
        )
        == 0
    )
    assert "web/mod3.py" not in compute_drift(root).rows
    assert verify_feature(ctx, root, "web").status == VerifyStatus.ALREADY_CLEAN
    assert "web" not in compute_reconcile_report(ctx, root).drifted_features


@pytest.mark.integration
def test_dropped_owner_does_not_block_verify(tmp_path: Path) -> None:
    root = _repo(tmp_path, ["web/a.py"])
    ctx = root / ".context"
    (root / "web" / "mod3.py").unlink()

    assert compute_drift(root).rows == ()
    assert verify_feature(ctx, root, "web").status == VerifyStatus.ALREADY_CLEAN
