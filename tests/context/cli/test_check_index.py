"""`dummyindex context check` fails on a spliced `features/INDEX.json`.

The merge `db5128d` left duplicate ids, entries with no `feature_id` and features
with no entry, and nothing noticed. `check` now compares the index on disk with
what the `feature.json` files derive (read-only).
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

from dummyindex.context.build.manifest import DriftReport
from dummyindex.context.cli import check
from dummyindex.context.domains.features.indexes import rebuild_index


@pytest.fixture(autouse=True)
def _clean_drift(monkeypatch: pytest.MonkeyPatch) -> None:
    """Isolate the index check: report no source drift."""
    monkeypatch.setattr(
        "dummyindex.context.build.manifest.compare",
        lambda *a, **k: DriftReport(added=(), modified=(), removed=()),
    )
    # `pipeline.io.detect` the attribute is the function; the module is in sys.modules.
    detect_module = importlib.import_module("dummyindex.context.pipeline.io.detect")
    monkeypatch.setattr(detect_module, "detect", lambda *a, **k: {"files": {}})


def _feature(root: Path, fid: str) -> None:
    d = root / ".context" / "features" / fid
    d.mkdir(parents=True, exist_ok=True)
    (d / "feature.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "feature_id": fid,
                "kind": "community",
                "name": fid,
                "summary": None,
                "members": ["m"],
                "files": [f"{fid}.py"],
                "entry_points": [],
                "flow_ids": [],
                "confidence": "EXTRACTED",
            }
        ),
        encoding="utf-8",
    )


def _index(root: Path, entries: list[dict]) -> None:
    (root / ".context" / "features" / "INDEX.json").write_text(
        json.dumps({"schema_version": 1, "features": entries, "flow_count": 0}),
        encoding="utf-8",
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _feature(tmp_path, "alpha")
    _feature(tmp_path, "beta")
    rebuild_index(tmp_path / ".context")
    return tmp_path


def _run(root: Path, *extra: str) -> int:
    return check.run(["--root", str(root), *extra])


@pytest.mark.unit
def test_derived_index_passes(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run(repo) == 0
    assert "clean" in capsys.readouterr().out


@pytest.mark.unit
def test_duplicate_feature_id_fails(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = {"feature_id": "alpha", "path": "features/alpha/"}
    _index(repo, [entry, dict(entry), {"feature_id": "beta"}])

    assert _run(repo) == 1
    out = capsys.readouterr().out
    assert "INDEX.json is inconsistent" in out
    assert "duplicate feature_id 'alpha'" in out
    assert "refresh-indexes" in out


@pytest.mark.unit
def test_entry_without_feature_id_fails(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _index(repo, [{"feature_id": "alpha"}, {"feature_id": "beta"}, {"name": "x"}])

    assert _run(repo) == 1
    assert "1 entry without feature_id" in capsys.readouterr().out


@pytest.mark.unit
def test_feature_folder_without_entry_fails(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _index(repo, [{"feature_id": "alpha"}])

    assert _run(repo) == 1
    assert "no entry for feature 'beta'" in capsys.readouterr().out


@pytest.mark.unit
def test_entry_without_folder_fails(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _index(repo, [{"feature_id": n} for n in ("alpha", "beta", "ghost")])

    assert _run(repo) == 1
    assert "entry 'ghost' has no feature folder" in capsys.readouterr().out


@pytest.mark.unit
def test_missing_index_with_features_fails(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / ".context" / "features" / "INDEX.json").unlink()

    assert _run(repo) == 1
    assert "INDEX.json is missing" in capsys.readouterr().out


@pytest.mark.unit
def test_unreadable_index_fails(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / ".context" / "features" / "INDEX.json").write_text(
        "<<<<<<< HEAD\n{", encoding="utf-8"
    )

    assert _run(repo) == 1
    assert "INDEX.json is unreadable" in capsys.readouterr().out


@pytest.mark.unit
def test_stale_counts_alone_do_not_fail(repo: Path) -> None:
    """Counts drift after enrichment; `refresh-indexes` fixes it, not a failure."""
    index = repo / ".context" / "features" / "INDEX.json"
    payload = json.loads(index.read_text(encoding="utf-8"))
    payload["features"][0]["file_count"] = 99
    index.write_text(json.dumps(payload), encoding="utf-8")

    assert _run(repo) == 0


@pytest.mark.unit
def test_no_features_dir_is_not_checked(tmp_path: Path) -> None:
    (tmp_path / ".context").mkdir()

    assert _run(tmp_path) == 0


@pytest.mark.unit
def test_quiet_keeps_the_failing_exit_code_silent(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _index(repo, [{"feature_id": "alpha"}])

    assert _run(repo, "--quiet") == 1
    assert capsys.readouterr().out == ""


@pytest.mark.unit
def test_check_does_not_modify_the_index(repo: Path) -> None:
    index = repo / ".context" / "features" / "INDEX.json"
    _index(repo, [{"feature_id": "alpha"}])
    before = index.read_bytes()

    _run(repo)

    assert index.read_bytes() == before
