"""Lane C X2: an orphaned anchor marks only features with no doc basis."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build.doc_basis import FeatureBasis, write_basis
from dummyindex.context.build.enriched_refresh import refresh_deterministic_artifacts
from dummyindex.context.build.runner import build_all

pytestmark = pytest.mark.integration

_ORPHAN = "0123456789abcdef0123456789abcdef01234567"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/auth.py").write_text("def login():\n    return 1\n", encoding="utf-8")
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t.t")
    _git(root, "config", "user.name", "t")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    build_all(root)
    meta_path = root / ".context/meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["indexed_commit"] = _ORPHAN
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return root


def _feature(root: Path, fid: str) -> Path:
    feature = root / ".context/features" / fid
    feature.mkdir(parents=True)
    (feature / "feature.json").write_text(
        json.dumps({"feature_id": fid, "name": fid, "confidence": "INFERRED"}) + "\n",
        encoding="utf-8",
    )
    return feature


def test_marker_skips_features_with_a_basis(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    based = _feature(root, "based")
    write_basis(based, FeatureBasis(feature_id="based"))
    bare = _feature(root, "bare")

    refresh_deterministic_artifacts(root)

    assert not (based / ".pending-enrichment").exists()
    assert (bare / ".pending-enrichment").exists()
