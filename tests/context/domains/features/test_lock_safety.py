"""Every feature op takes the `.context` write lock; scaffold is race- and crash-safe.

Hold the lock from the test, shrink the op's timeout, expect `TimeoutError`.
"""

from __future__ import annotations

import functools
import json
from collections.abc import Callable
from pathlib import Path

import pytest

from dummyindex.context.domains.features import (
    FeatureRenameError,
    assign_files,
    merge_feature,
    ops,
    placement,
    remove_feature,
    remove_flow,
    rename_feature,
    scaffold_feature,
    unassign_files,
)
from dummyindex.context.shared.atomic_io import context_write_lock


def _feature(fdir: Path, fid: str, files: list[str]) -> None:
    d = fdir / fid
    d.mkdir(parents=True, exist_ok=True)
    (d / "feature.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "feature_id": fid,
                "kind": "community",
                "name": fid,
                "summary": None,
                "members": [],
                "files": files,
                "entry_points": [],
                "flow_ids": ["flow-001"],
                "confidence": "EXTRACTED",
            }
        ),
        encoding="utf-8",
    )
    (d / "spec.md").write_text(f"# {fid}\n", encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "repo"
    (root / "app").mkdir(parents=True)
    for n in ("a", "b", "c"):
        (root / "app" / f"{n}.py").write_text("x = 1\n", encoding="utf-8")
    fdir = root / ".context" / "features"
    _feature(fdir, "one", ["app/a.py", "app/b.py"])
    _feature(fdir, "two", ["app/c.py"])
    return root, fdir


def _ops(root: Path, fdir: Path) -> dict[str, Callable[[], object]]:
    return {
        "rename": lambda: rename_feature(fdir, from_id="one", to_id="uno"),
        "merge": lambda: merge_feature(
            fdir, from_id="one", into_id="two", as_section="supporting"
        ),
        "remove_flow": lambda: remove_flow(fdir, feature_id="one", flow_id="flow-001"),
        "assign": lambda: assign_files(
            fdir, repo_root=root, feature_id="two", files=[root / "app" / "a.py"]
        ),
        "unassign": lambda: unassign_files(
            fdir, repo_root=root, feature_id="one", files=[root / "app" / "b.py"]
        ),
        "remove": lambda: remove_feature(
            fdir, feature_id="two", repo_root=root, force=True
        ),
        "scaffold": lambda: scaffold_feature(
            fdir,
            repo_root=root,
            feature_id="three",
            name="Three",
            files=[root / "app" / "a.py"],
        ),
    }


@pytest.mark.unit
@pytest.mark.parametrize(
    "op", ["rename", "merge", "remove_flow", "assign", "unassign", "remove", "scaffold"]
)
def test_op_waits_for_the_write_lock(
    op: str, repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, fdir = repo
    short = functools.partial(context_write_lock, timeout=0.2)
    monkeypatch.setattr(ops, "context_write_lock", short)
    monkeypatch.setattr(placement, "context_write_lock", short)
    before = (fdir / "one" / "feature.json").read_bytes()

    with context_write_lock(fdir.parent):
        with pytest.raises(TimeoutError):
            _ops(root, fdir)[op]()

    # Nothing was written while another writer held the lock.
    assert (fdir / "one" / "feature.json").read_bytes() == before
    assert not (fdir / "three").exists()
    assert not (fdir / "uno").exists()


@pytest.mark.unit
def test_scaffold_existence_check_is_made_inside_the_lock(
    repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Another writer creates the id while we wait: we must see it, not clobber it."""
    root, fdir = repo
    real = placement.context_write_lock

    def racing(context_dir: Path, **kw: object):
        # The competitor finishes before our turn, so our entry sees its dir.
        winner = fdir / "three"
        winner.mkdir()
        (winner / "feature.json").write_text('{"feature_id": "three"}', "utf-8")
        return real(context_dir, **kw)

    monkeypatch.setattr(placement, "context_write_lock", racing)

    with pytest.raises(FeatureRenameError, match="already exists"):
        scaffold_feature(
            fdir,
            repo_root=root,
            feature_id="three",
            name="Three",
            files=[root / "app" / "a.py"],
        )

    assert (fdir / "three" / "feature.json").read_text("utf-8") == (
        '{"feature_id": "three"}'
    )


@pytest.mark.unit
def test_scaffold_removes_its_half_made_dir_when_the_record_write_fails(
    repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, fdir = repo

    def boom(path: Path, payload: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(placement, "_write_json", boom)

    with pytest.raises(OSError, match="disk full"):
        scaffold_feature(
            fdir,
            repo_root=root,
            feature_id="three",
            name="Three",
            files=[root / "app" / "a.py"],
        )

    assert not (fdir / "three").exists()
    # The failed id is free again.
    monkeypatch.undo()
    scaffold_feature(
        fdir,
        repo_root=root,
        feature_id="three",
        name="Three",
        files=[root / "app" / "a.py"],
    )
    assert (fdir / "three" / "feature.json").is_file()


@pytest.mark.unit
def test_scaffold_keeps_an_indexable_feature_once_its_record_exists(
    repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Failure after `feature.json`: the feature stays so `assign-files` can finish."""
    root, fdir = repo

    def boom(*a: object, **k: object) -> None:
        raise OSError("marker failed")

    monkeypatch.setattr(placement, "_write_pending_marker", boom)

    with pytest.raises(OSError, match="marker failed"):
        scaffold_feature(
            fdir,
            repo_root=root,
            feature_id="three",
            name="Three",
            files=[root / "app" / "a.py"],
        )

    assert (fdir / "three" / "feature.json").is_file()


@pytest.mark.unit
def test_write_section_waits_for_the_write_lock(
    repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _root, fdir = repo
    monkeypatch.setattr(
        ops, "context_write_lock", functools.partial(context_write_lock, timeout=0.2)
    )
    source = tmp_path / "plan-src.md"
    source.write_text("# plan\n", encoding="utf-8")

    with context_write_lock(fdir.parent):
        with pytest.raises(TimeoutError):
            ops.write_section(
                fdir, feature_id="one", section="plan", source_file=source
            )

    assert not (fdir / "one" / "plan.md").exists()


@pytest.mark.unit
def test_clear_pending_enrichment_waits_for_the_write_lock(
    repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _root, fdir = repo
    monkeypatch.setattr(
        placement,
        "context_write_lock",
        functools.partial(context_write_lock, timeout=0.2),
    )
    marker = fdir / "one" / placement.PENDING_ENRICHMENT_MARKER
    marker.write_text("pending\n", encoding="utf-8")

    with context_write_lock(fdir.parent):
        with pytest.raises(TimeoutError):
            placement.clear_pending_enrichment(fdir, "one")

    assert marker.is_file()


@pytest.mark.unit
def test_merge_writes_its_council_log_after_releasing_the_lock(
    repo: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """`append_log` locks `.context` itself; the lock is not re-entrant."""
    _root, fdir = repo
    seen: list[str] = []

    def locking_append_log(features_dir: Path, **kw: object) -> None:
        with context_write_lock(features_dir.parent, timeout=0.2):
            seen.append(str(kw["feature_id"]))

    monkeypatch.setattr(
        "dummyindex.context.domains.council.append_log", locking_append_log
    )

    result = merge_feature(fdir, from_id="one", into_id="two", as_section="supporting")

    assert seen == ["two"]
    assert "features/two/council/_council-log.json" in result.files_touched
