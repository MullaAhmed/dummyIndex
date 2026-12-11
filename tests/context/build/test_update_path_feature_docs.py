"""Lane C X4: the refresh keeps features/<id>/docs.md and INDEX.json derived."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build.enriched_refresh import refresh_deterministic_artifacts
from dummyindex.context.build.runner import build_all

pytestmark = pytest.mark.integration


def _tiny_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/auth.py").write_text("def login():\n    return 1\n", encoding="utf-8")
    build_all(root)
    return root


def _curated_feature(root: Path) -> Path:
    feature = root / ".context/features/auth"
    feature.mkdir(parents=True)
    (feature / "feature.json").write_text(
        json.dumps(
            {
                "feature_id": "auth",
                "name": "Auth",
                "summary": "Login flow.",
                "confidence": "INFERRED",
                "files": ["src/auth.py"],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (feature / "spec.md").write_text("# Auth\nsentinel\n", encoding="utf-8")
    return feature


def test_refresh_regenerates_feature_docs_and_index(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    feature = _curated_feature(root)
    # No catalog doc matches "auth": regenerate drops a docs.md it cannot back.
    (feature / "docs.md").write_text("stale\n", encoding="utf-8")

    refresh_deterministic_artifacts(root)

    assert not (feature / "docs.md").exists()
    index = json.loads(
        (root / ".context/features/INDEX.json").read_text(encoding="utf-8")
    )
    assert "auth" in [f["feature_id"] for f in index["features"]]


def test_refresh_leaves_curated_spec_untouched(tmp_path: Path) -> None:
    root = _tiny_repo(tmp_path)
    feature = _curated_feature(root)
    before = (feature / "spec.md").read_bytes()

    refresh_deterministic_artifacts(root)

    assert (feature / "spec.md").read_bytes() == before
