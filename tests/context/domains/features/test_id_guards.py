"""Feature and flow ids are validated before any path is built from them.

An unvalidated id like ``../outside`` made rename, merge, remove-flow,
section-write, assign, unassign and mark-enriched act on a directory outside
``features/``. Each case plants a sibling that must survive.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from dummyindex.context.domains.features import (
    FeatureRenameError,
    assign_files,
    clear_pending_enrichment,
    merge_feature,
    remove_flow,
    rename_feature,
    unassign_files,
    write_section,
)
from dummyindex.context.domains.features.constants import PENDING_ENRICHMENT_MARKER


def _feature(fdir: Path, fid: str) -> None:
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
                "files": ["app/a.py", "app/b.py"],
                "entry_points": [],
                "flow_ids": ["flow-001"],
                "confidence": "EXTRACTED",
            }
        ),
        encoding="utf-8",
    )
    (d / "spec.md").write_text(f"# {fid}\n", encoding="utf-8")


@pytest.fixture
def world(tmp_path: Path) -> tuple[Path, Path, Path]:
    """``(repo root, features dir, outside)``; ``outside`` is a sibling of ``features/``."""
    root = tmp_path / "repo"
    (root / "app").mkdir(parents=True)
    for n in ("a", "b"):
        (root / "app" / f"{n}.py").write_text("x = 1\n", encoding="utf-8")
    fdir = root / ".context" / "features"
    _feature(fdir, "one")
    _feature(fdir, "two")
    outside = root / ".context" / "outside"
    _feature(root / ".context", "outside")  # has feature.json + spec.md
    (outside / "flows").mkdir()
    (outside / "flows" / "flow-001.json").write_text("{}", encoding="utf-8")
    (outside / PENDING_ENRICHMENT_MARKER).write_text("marker", encoding="utf-8")
    return root, fdir, outside


def _snapshot(path: Path) -> dict[str, bytes]:
    return {
        p.relative_to(path).as_posix(): p.read_bytes()
        for p in sorted(path.rglob("*"))
        if p.is_file()
    }


@pytest.mark.unit
@pytest.mark.parametrize("bad", ["../outside", "..", ".", " ", "a/b", "..\\outside"])
def test_every_op_rejects_an_unsafe_feature_id(
    bad: str, world: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    root, fdir, outside = world
    src = tmp_path / "section.md"
    src.write_text("body\n", encoding="utf-8")
    ops: dict[str, Callable[[], object]] = {
        "rename": lambda: rename_feature(fdir, from_id=bad, to_id="moved"),
        "merge": lambda: merge_feature(
            fdir, from_id=bad, into_id="two", as_section="supporting"
        ),
        "remove_flow": lambda: remove_flow(fdir, feature_id=bad, flow_id="flow-001"),
        "write_section": lambda: write_section(
            fdir, feature_id=bad, section="spec", source_file=src
        ),
        "assign": lambda: assign_files(
            fdir, repo_root=root, feature_id=bad, files=[root / "app" / "a.py"]
        ),
        "unassign": lambda: unassign_files(
            fdir, repo_root=root, feature_id=bad, files=[root / "app" / "b.py"]
        ),
        "clear_pending": lambda: clear_pending_enrichment(fdir, bad),
    }
    before = _snapshot(fdir.parent)
    for name, op in ops.items():
        with pytest.raises(FeatureRenameError):
            op()
        assert _snapshot(fdir.parent) == before, name
    assert fdir.is_dir()
    assert outside.is_dir()


@pytest.mark.unit
def test_merge_rejects_an_unsafe_source_before_deleting_it(
    world: tuple[Path, Path, Path],
) -> None:
    _root, fdir, outside = world
    with pytest.raises(FeatureRenameError):
        merge_feature(
            fdir, from_id="../outside", into_id="two", as_section="supporting"
        )
    assert (outside / "feature.json").is_file()


@pytest.mark.unit
@pytest.mark.parametrize("bad", ["../../victim", "..", "a/b", "a\\b", "", ".hidden"])
def test_remove_flow_rejects_an_unsafe_flow_id(
    bad: str, world: tuple[Path, Path, Path]
) -> None:
    _root, fdir, _outside = world
    (fdir / "one" / "flows").mkdir()
    victim = fdir / "victim.json"
    victim.write_text("keep", encoding="utf-8")
    with pytest.raises(FeatureRenameError):
        remove_flow(fdir, feature_id="one", flow_id=bad)
    assert victim.read_text(encoding="utf-8") == "keep"


@pytest.mark.unit
def test_remove_flow_keeps_a_legacy_flow_id_as_written(
    world: tuple[Path, Path, Path],
) -> None:
    """A flow id is matched verbatim: it is never lowercased."""
    _root, fdir, _outside = world
    flows = fdir / "one" / "flows"
    flows.mkdir()
    (flows / "Flow_1.json").write_text("{}", encoding="utf-8")
    payload = json.loads((fdir / "one" / "feature.json").read_text("utf-8"))
    payload["flow_ids"] = ["Flow_1"]
    (fdir / "one" / "feature.json").write_text(json.dumps(payload), "utf-8")

    remove_flow(fdir, feature_id="one", flow_id="Flow_1")

    assert not (flows / "Flow_1.json").exists()
    assert (
        json.loads((fdir / "one" / "feature.json").read_text("utf-8"))["flow_ids"] == []
    )


@pytest.mark.unit
def test_write_section_rejects_a_backslash_traversal_name(
    world: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    _root, fdir, _outside = world
    src = tmp_path / "section.md"
    src.write_text("body\n", encoding="utf-8")
    with pytest.raises(FeatureRenameError):
        write_section(
            fdir, feature_id="one", section="sub\\..\\..\\escape", source_file=src
        )
    assert not (fdir / "escape.md").exists()
