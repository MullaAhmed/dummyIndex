"""`rebuild_index`: INDEX.json is derived from each `feature.json`, never patched.

The merge `db5128d` spliced the hand-patched index (duplicates, entries with no
`feature_id`, features lost). A derived index repairs all of it on the next run.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.domains.features import (
    FeatureRenameError,
    assign_files,
    merge_feature,
    remove_feature,
    remove_flow,
    rename_feature,
    scaffold_feature,
    unassign_files,
)
from dummyindex.context.domains.features.indexes import (
    rebuild_index,
    refresh_features_index_md,
)


def _feature_json(fid: str, **over: object) -> dict:
    base: dict = {
        "schema_version": 1,
        "feature_id": fid,
        "kind": "community",
        "name": fid.title(),
        "summary": f"{fid} summary",
        "members": ["m1", "m2"],
        "files": [f"src/{fid}.py"],
        "entry_points": ["m1"],
        "flow_ids": [],
        "confidence": "INFERRED",
    }
    base.update(over)
    return base


def _write_feature(features_dir: Path, fid: str, **over: object) -> None:
    d = features_dir / fid
    d.mkdir(parents=True, exist_ok=True)
    (d / "feature.json").write_text(json.dumps(_feature_json(fid, **over)), "utf-8")


def _read_index(features_dir: Path) -> dict:
    return json.loads((features_dir / "INDEX.json").read_text(encoding="utf-8"))


@pytest.fixture
def ctx(tmp_path: Path) -> Path:
    context_dir = tmp_path / ".context"
    (context_dir / "features").mkdir(parents=True)
    return context_dir


@pytest.mark.unit
def test_rebuild_derives_one_entry_per_feature_sorted(ctx: Path) -> None:
    fdir = ctx / "features"
    _write_feature(fdir, "zeta")
    _write_feature(fdir, "alpha", members=["a", "b", "c"], flow_ids=["flow-001"])

    result = rebuild_index(ctx)

    index = _read_index(fdir)
    assert [e["feature_id"] for e in index["features"]] == ["alpha", "zeta"]
    alpha = index["features"][0]
    assert alpha["member_count"] == 3
    assert alpha["file_count"] == 1
    assert alpha["entry_point_count"] == 1
    assert alpha["flow_count"] == 1
    assert alpha["path"] == "features/alpha/"
    assert alpha["confidence"] == "INFERRED"
    assert index["schema_version"] == 1
    assert index["flow_count"] == 1
    assert result.changed is True
    assert result.warnings == ()


@pytest.mark.unit
def test_rebuild_repairs_spliced_index(ctx: Path) -> None:
    """Duplicates, id-less entries and missing features all heal."""
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    _write_feature(fdir, "beta")
    _write_feature(fdir, "gamma")
    (fdir / "INDEX.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "flow_count": 0,
                "features": [
                    {"feature_id": "alpha", "name": "old"},
                    {"feature_id": "alpha", "name": "old dup"},
                    {"name": "no id", "path": "features/beta/"},
                    {"feature_id": "ghost", "name": "gone"},
                ],
            }
        ),
        encoding="utf-8",
    )

    rebuild_index(ctx)

    ids = [e["feature_id"] for e in _read_index(fdir)["features"]]
    assert ids == ["alpha", "beta", "gamma"]


@pytest.mark.unit
def test_rebuild_keeps_extra_top_level_fields(ctx: Path) -> None:
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    (fdir / "INDEX.json").write_text(
        json.dumps({"schema_version": 1, "features": [], "flow_count": 9, "note": "x"}),
        encoding="utf-8",
    )

    rebuild_index(ctx)

    index = _read_index(fdir)
    assert index["note"] == "x"
    assert index["flow_count"] == 0  # recomputed, not carried


@pytest.mark.unit
def test_rebuild_ignores_dirs_without_feature_json(ctx: Path) -> None:
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    (fdir / "symbol-graph.parts").mkdir()
    (fdir / "symbol-graph.parts" / "part-0.json").write_text("{}", encoding="utf-8")

    result = rebuild_index(ctx)

    assert [e["feature_id"] for e in _read_index(fdir)["features"]] == ["alpha"]
    assert result.warnings == ()


@pytest.mark.unit
def test_rebuild_does_not_treat_basis_json_as_a_feature(ctx: Path) -> None:
    """Lane B adds `basis.json` beside `feature.json`; it is not a record."""
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    (fdir / "alpha" / "basis.json").write_text('{"files": {}}', encoding="utf-8")

    rebuild_index(ctx)

    assert [e["feature_id"] for e in _read_index(fdir)["features"]] == ["alpha"]


@pytest.mark.unit
def test_dry_run_warns_on_corrupt_feature_json(ctx: Path) -> None:
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    (fdir / "broken").mkdir()
    (fdir / "broken" / "feature.json").write_text("{not json", encoding="utf-8")

    result = rebuild_index(ctx, write=False)

    assert [e["feature_id"] for e in result.index["features"]] == ["alpha"]
    assert len(result.warnings) == 1
    assert "broken" in result.warnings[0]
    assert not (fdir / "INDEX.json").exists()


def _index_with_two(fdir: Path) -> bytes:
    """Index two features, then corrupt ``broken``; returns the index bytes on disk."""
    _write_feature(fdir, "alpha")
    _write_feature(fdir, "broken")
    rebuild_index(fdir.parent)
    return (fdir / "INDEX.json").read_bytes()


@pytest.mark.unit
@pytest.mark.parametrize("garbage", ["{not json", "[1, 2]"])
def test_rebuild_refuses_to_drop_an_unreadable_record(ctx: Path, garbage: str) -> None:
    """A corrupt sibling must not vanish from INDEX.json as a side effect."""
    fdir = ctx / "features"
    before = _index_with_two(fdir)
    (fdir / "broken" / "feature.json").write_text(garbage, encoding="utf-8")
    _write_feature(fdir, "alpha", members=["a", "b"])  # the index would change

    with pytest.raises(FeatureRenameError, match="features/broken/feature.json"):
        rebuild_index(ctx)

    assert (fdir / "INDEX.json").read_bytes() == before


@pytest.mark.unit
def test_refresh_index_md_refuses_over_an_unreadable_record(ctx: Path) -> None:
    fdir = ctx / "features"
    _index_with_two(fdir)
    (fdir / "INDEX.md").write_text("old\n", encoding="utf-8")
    (fdir / "broken" / "feature.json").write_text("{", encoding="utf-8")

    with pytest.raises(FeatureRenameError, match="broken"):
        refresh_features_index_md(fdir)

    assert (fdir / "INDEX.md").read_text(encoding="utf-8") == "old\n"
    ids = [e["feature_id"] for e in _read_index(fdir)["features"]]
    assert ids == ["alpha", "broken"]


@pytest.mark.unit
def test_rebuild_dir_name_wins_over_mismatched_feature_id(ctx: Path) -> None:
    fdir = ctx / "features"
    _write_feature(fdir, "alpha", feature_id="other")

    result = rebuild_index(ctx)

    assert [e["feature_id"] for e in _read_index(fdir)["features"]] == ["alpha"]
    assert any("alpha" in w for w in result.warnings)


@pytest.mark.unit
def test_rebuild_is_idempotent_and_skips_write_when_unchanged(ctx: Path) -> None:
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    rebuild_index(ctx)
    first = (fdir / "INDEX.json").read_bytes()
    mtime = (fdir / "INDEX.json").stat().st_mtime_ns

    again = rebuild_index(ctx)

    assert again.changed is False
    assert (fdir / "INDEX.json").read_bytes() == first
    assert (fdir / "INDEX.json").stat().st_mtime_ns == mtime


@pytest.mark.unit
def test_rebuild_dry_run_writes_nothing_and_reports_diff(ctx: Path) -> None:
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    _write_feature(fdir, "beta")
    (fdir / "INDEX.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "flow_count": 0,
                "features": [{"feature_id": "alpha"}, {"feature_id": "ghost"}],
            }
        ),
        encoding="utf-8",
    )
    before = (fdir / "INDEX.json").read_bytes()

    result = rebuild_index(ctx, write=False)

    assert (fdir / "INDEX.json").read_bytes() == before
    assert result.changed is True
    assert result.added == ("beta",)
    assert result.removed == ("ghost",)
    assert result.index["features"][0]["feature_id"] == "alpha"


@pytest.mark.unit
def test_rebuild_survives_corrupt_existing_index(ctx: Path) -> None:
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    (fdir / "INDEX.json").write_text("<<<<<<< HEAD\n{", encoding="utf-8")

    rebuild_index(ctx)

    assert [e["feature_id"] for e in _read_index(fdir)["features"]] == ["alpha"]


@pytest.mark.unit
def test_refresh_features_index_md_repairs_index_json_first(ctx: Path) -> None:
    """`refresh-indexes` (documented repair path) now fixes INDEX.json too."""
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    (fdir / "INDEX.json").write_text(
        json.dumps({"schema_version": 1, "features": [{"name": "x"}]}),
        encoding="utf-8",
    )

    refresh_features_index_md(fdir)

    assert [e["feature_id"] for e in _read_index(fdir)["features"]] == ["alpha"]
    assert "./None/" not in (fdir / "INDEX.md").read_text(encoding="utf-8")


# --- placement / ops go through rebuild_index, not in-place patching


def _repo(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    (repo / "app").mkdir(parents=True)
    for name in ("auth", "session", "other"):
        (repo / "app" / f"{name}.py").write_text("x = 1\n", encoding="utf-8")
    features_dir = repo / ".context" / "features"
    features_dir.mkdir(parents=True)
    return repo, features_dir


@pytest.mark.unit
def test_scaffold_repairs_spliced_index(tmp_path: Path) -> None:
    repo, fdir = _repo(tmp_path)
    _write_feature(fdir, "existing")
    (fdir / "INDEX.json").write_text(
        json.dumps({"schema_version": 1, "features": [{"name": "junk"}]}),
        encoding="utf-8",
    )

    scaffold_feature(
        fdir,
        repo_root=repo,
        feature_id="auth",
        name="Auth",
        files=[repo / "app" / "auth.py"],
    )

    ids = [e["feature_id"] for e in _read_index(fdir)["features"]]
    assert ids == ["auth", "existing"]


@pytest.mark.unit
def test_assign_adds_missing_index_entry(tmp_path: Path) -> None:
    """`_update_index_counts` used to be a silent no-op for an absent id."""
    repo, fdir = _repo(tmp_path)
    _write_feature(fdir, "auth", files=["app/auth.py"], members=[])
    (fdir / "INDEX.json").write_text(
        json.dumps({"schema_version": 1, "features": [], "flow_count": 0}),
        encoding="utf-8",
    )

    assign_files(
        fdir, repo_root=repo, feature_id="auth", files=[repo / "app" / "session.py"]
    )

    entry = _read_index(fdir)["features"][0]
    assert entry["feature_id"] == "auth"
    assert entry["file_count"] == 2


@pytest.mark.unit
def test_unassign_updates_counts_via_rebuild(tmp_path: Path) -> None:
    repo, fdir = _repo(tmp_path)
    _write_feature(fdir, "auth", files=["app/auth.py", "app/session.py"], members=[])

    unassign_files(
        fdir, repo_root=repo, feature_id="auth", files=[repo / "app" / "session.py"]
    )

    assert _read_index(fdir)["features"][0]["file_count"] == 1


@pytest.mark.unit
def test_remove_feature_drops_entry_and_heals_duplicates(tmp_path: Path) -> None:
    repo, fdir = _repo(tmp_path)
    _write_feature(fdir, "keep", files=[])
    _write_feature(fdir, "gone", files=[])
    (fdir / "INDEX.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "features": [{"feature_id": "keep"}, {"feature_id": "keep"}],
            }
        ),
        encoding="utf-8",
    )

    remove_feature(fdir, feature_id="gone", repo_root=repo, force=True)

    assert [e["feature_id"] for e in _read_index(fdir)["features"]] == ["keep"]


@pytest.mark.unit
def test_rename_updates_index_from_feature_json(tmp_path: Path) -> None:
    _, fdir = _repo(tmp_path)
    _write_feature(fdir, "old-id", name="old-id")
    rebuild_index(fdir.parent)

    rename_feature(fdir, from_id="old-id", to_id="new-id", new_name="New Name")

    entries = _read_index(fdir)["features"]
    assert [e["feature_id"] for e in entries] == ["new-id"]
    assert entries[0]["name"] == "New Name"
    assert entries[0]["path"] == "features/new-id/"
    assert entries[0]["confidence"] == "INFERRED"


@pytest.mark.unit
def test_merge_folds_counts_and_drops_source(tmp_path: Path) -> None:
    _, fdir = _repo(tmp_path)
    _write_feature(fdir, "src", files=["a.py"], members=["x"])
    _write_feature(fdir, "dst", files=["b.py"], members=["y"])
    (fdir / "src" / "spec.md").write_text("# src\n", encoding="utf-8")
    rebuild_index(fdir.parent)

    merge_feature(fdir, from_id="src", into_id="dst", as_section="supporting")

    entries = _read_index(fdir)["features"]
    assert [e["feature_id"] for e in entries] == ["dst"]
    assert entries[0]["file_count"] == 2
    assert entries[0]["member_count"] == 2


@pytest.mark.unit
def test_remove_flow_updates_flow_counts(tmp_path: Path) -> None:
    _, fdir = _repo(tmp_path)
    _write_feature(fdir, "auth", flow_ids=["flow-001", "flow-002"])
    flows = fdir / "auth" / "flows"
    flows.mkdir()
    (flows / "flow-001.json").write_text("{}", encoding="utf-8")
    rebuild_index(fdir.parent)
    assert _read_index(fdir)["flow_count"] == 2

    remove_flow(fdir, feature_id="auth", flow_id="flow-001")

    index = _read_index(fdir)
    assert index["features"][0]["flow_count"] == 1
    assert index["flow_count"] == 1


@pytest.mark.unit
def test_scaffold_still_rejects_existing_feature(tmp_path: Path) -> None:
    repo, fdir = _repo(tmp_path)
    _write_feature(fdir, "auth")
    with pytest.raises(FeatureRenameError, match="already exists"):
        scaffold_feature(
            fdir,
            repo_root=repo,
            feature_id="auth",
            name="Auth",
            files=[repo / "app" / "auth.py"],
        )


@pytest.mark.unit
def test_placement_op_takes_the_write_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Multi-step writes hold `context_write_lock` (no lost updates)."""
    import dummyindex.context.domains.features.placement as placement

    repo, fdir = _repo(tmp_path)
    seen: list[Path] = []
    real = placement.context_write_lock

    def spy(context_dir: Path, **kw: object):
        seen.append(context_dir)
        return real(context_dir, **kw)

    monkeypatch.setattr(placement, "context_write_lock", spy)

    scaffold_feature(
        fdir,
        repo_root=repo,
        feature_id="auth",
        name="Auth",
        files=[repo / "app" / "auth.py"],
    )

    assert seen == [fdir.parent.resolve()]


@pytest.mark.unit
def test_corrupt_feature_json_warning_reaches_stderr(
    ctx: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A read-only index check still says which feature it left out."""
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    (fdir / "broken").mkdir()
    (fdir / "broken" / "feature.json").write_text("{not json", encoding="utf-8")

    rebuild_index(ctx, write=False)

    err = capsys.readouterr().err
    assert "warning:" in err
    assert "features/broken/feature.json" in err


def _tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


@pytest.fixture
def corrupt_sibling(tmp_path: Path) -> tuple[Path, Path]:
    """Features ``auth`` and ``other`` (both with flow-001), ``broken`` unreadable."""
    repo, fdir = _repo(tmp_path)
    _write_feature(
        fdir, "auth", files=["app/auth.py", "app/session.py"], flow_ids=["flow-001"]
    )
    _write_feature(fdir, "other", files=["app/other.py"], flow_ids=["flow-001"])
    _write_feature(fdir, "broken")
    rebuild_index(fdir.parent)
    (fdir / "broken" / "feature.json").write_text("{", encoding="utf-8")
    return repo, fdir


@pytest.mark.unit
@pytest.mark.parametrize(
    "op",
    ["assign", "unassign", "scaffold", "remove", "rename", "merge", "remove_flow"],
)
def test_op_refuses_before_writing_when_a_sibling_is_corrupt(
    op: str, corrupt_sibling: tuple[Path, Path]
) -> None:
    """The refusal comes before the op's first write, so nothing is half-applied."""
    repo, fdir = corrupt_sibling
    ops = {
        "assign": lambda: assign_files(
            fdir,
            repo_root=repo,
            feature_id="auth",
            files=[repo / "app" / "session.py"],
        ),
        "unassign": lambda: unassign_files(
            fdir, repo_root=repo, feature_id="auth", files=[repo / "app" / "auth.py"]
        ),
        "scaffold": lambda: scaffold_feature(
            fdir,
            repo_root=repo,
            feature_id="fresh",
            name="Fresh",
            files=[repo / "app" / "session.py"],
        ),
        "remove": lambda: remove_feature(
            fdir, feature_id="other", repo_root=repo, force=True
        ),
        "rename": lambda: rename_feature(fdir, from_id="auth", to_id="login"),
        "merge": lambda: merge_feature(
            fdir, from_id="other", into_id="auth", as_section="supporting"
        ),
        "remove_flow": lambda: remove_flow(fdir, feature_id="auth", flow_id="flow-001"),
    }
    before = _tree(fdir.parent)

    with pytest.raises(FeatureRenameError, match="features/broken/feature.json"):
        ops[op]()

    assert _tree(fdir.parent) == before


@pytest.mark.unit
def test_remove_force_still_deletes_the_corrupt_feature_itself(
    corrupt_sibling: tuple[Path, Path],
) -> None:
    repo, fdir = corrupt_sibling

    remove_feature(fdir, feature_id="broken", repo_root=repo, force=True)

    assert not (fdir / "broken").exists()
    ids = [e["feature_id"] for e in _read_index(fdir)["features"]]
    assert ids == ["auth", "other"]


# --- lane B's per-feature `basis.json` rides with its folder


@pytest.mark.unit
def test_rename_moves_basis_json_with_the_folder(tmp_path: Path) -> None:
    _, fdir = _repo(tmp_path)
    _write_feature(fdir, "old-id", name="old-id")
    (fdir / "old-id" / "basis.json").write_text('{"k": 1}', encoding="utf-8")
    rebuild_index(fdir.parent)

    rename_feature(fdir, from_id="old-id", to_id="new-id")

    assert not (fdir / "old-id").exists()
    assert (fdir / "new-id" / "basis.json").read_text(encoding="utf-8") == '{"k": 1}'
    assert [e["feature_id"] for e in _read_index(fdir)["features"]] == ["new-id"]


@pytest.mark.unit
def test_remove_feature_deletes_basis_json(tmp_path: Path) -> None:
    repo, fdir = _repo(tmp_path)
    _write_feature(fdir, "gone", files=[])
    (fdir / "gone" / "basis.json").write_text("{}", encoding="utf-8")

    remove_feature(fdir, feature_id="gone", repo_root=repo, force=True)

    assert not (fdir / "gone").exists()


@pytest.mark.unit
def test_merge_does_not_copy_basis_json_into_target(tmp_path: Path) -> None:
    _, fdir = _repo(tmp_path)
    _write_feature(fdir, "src", files=["a.py"], members=[])
    _write_feature(fdir, "dst", files=["b.py"], members=[])
    (fdir / "src" / "spec.md").write_text("# src\n", encoding="utf-8")
    (fdir / "src" / "basis.json").write_text('{"owner": "src"}', encoding="utf-8")
    (fdir / "dst" / "basis.json").write_text('{"owner": "dst"}', encoding="utf-8")
    rebuild_index(fdir.parent)

    merge_feature(fdir, from_id="src", into_id="dst", as_section="supporting")

    assert not (fdir / "src").exists()
    assert (fdir / "dst" / "basis.json").read_text(encoding="utf-8") == (
        '{"owner": "dst"}'
    )
    assert "owner" not in (fdir / "dst" / "supporting.md").read_text(encoding="utf-8")


# --- legacy migration: curated name/summary/confidence that lived only in INDEX.json


def _bare_feature(features_dir: Path, fid: str, **keep: object) -> Path:
    """A feature.json with no name/summary/confidence keys (pre-derived layout)."""
    d = features_dir / fid
    d.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "feature_id": fid,
        "kind": "community",
        "members": [],
        "files": [],
        "entry_points": [],
        "flow_ids": [],
        **keep,
    }
    (d / "feature.json").write_text(json.dumps(payload), encoding="utf-8")
    return d / "feature.json"


def _old_index(features_dir: Path, entries: list[dict]) -> None:
    (features_dir / "INDEX.json").write_text(
        json.dumps({"schema_version": 1, "flow_count": 0, "features": entries}),
        encoding="utf-8",
    )


@pytest.mark.unit
def test_backfill_keeps_curated_metadata_from_old_index(ctx: Path) -> None:
    fdir = ctx / "features"
    record = _bare_feature(fdir, "alpha")
    _old_index(
        fdir,
        [
            {
                "feature_id": "alpha",
                "name": "Curated name",
                "summary": "Curated summary.",
                "confidence": "INFERRED",
                "path": "features/alpha/",
            }
        ],
    )

    result = rebuild_index(ctx)

    entry = _read_index(fdir)["features"][0]
    assert (entry["name"], entry["summary"], entry["confidence"]) == (
        "Curated name",
        "Curated summary.",
        "INFERRED",
    )
    saved = json.loads(record.read_text(encoding="utf-8"))
    assert saved["name"] == "Curated name"
    assert saved["confidence"] == "INFERRED"
    assert result.backfilled == ("alpha",)


@pytest.mark.unit
def test_backfill_never_overwrites_a_key_the_record_has(ctx: Path) -> None:
    fdir = ctx / "features"
    record = _bare_feature(fdir, "alpha", name="Record name")
    _old_index(
        fdir,
        [{"feature_id": "alpha", "name": "Index name", "summary": "From index."}],
    )

    rebuild_index(ctx)

    saved = json.loads(record.read_text(encoding="utf-8"))
    assert saved["name"] == "Record name"
    assert saved["summary"] == "From index."


@pytest.mark.unit
def test_backfill_dry_run_derives_but_writes_no_feature_json(ctx: Path) -> None:
    fdir = ctx / "features"
    record = _bare_feature(fdir, "alpha")
    before = record.read_bytes()
    _old_index(fdir, [{"feature_id": "alpha", "name": "Curated name"}])

    result = rebuild_index(ctx, write=False)

    assert record.read_bytes() == before
    assert result.index["features"][0]["name"] == "Curated name"
    assert result.backfilled == ("alpha",)


@pytest.mark.unit
def test_backfill_skips_conflicting_duplicates_and_warns(ctx: Path) -> None:
    fdir = ctx / "features"
    record = _bare_feature(fdir, "alpha")
    before = record.read_bytes()
    _old_index(
        fdir,
        [
            {"feature_id": "alpha", "name": "One"},
            {"feature_id": "alpha", "name": "Two"},
        ],
    )

    result = rebuild_index(ctx)

    assert record.read_bytes() == before
    assert result.backfilled == ()
    assert any("alpha" in w and "disagree" in w for w in result.warnings)


@pytest.mark.unit
def test_backfill_accepts_identical_duplicates(ctx: Path) -> None:
    fdir = ctx / "features"
    _bare_feature(fdir, "alpha")
    dup = {"feature_id": "alpha", "name": "Same", "path": "features/alpha/"}
    _old_index(fdir, [dup, dict(dup)])

    rebuild_index(ctx)

    assert _read_index(fdir)["features"][0]["name"] == "Same"


@pytest.mark.unit
def test_backfill_refuses_an_entry_that_points_at_another_folder(ctx: Path) -> None:
    """A spliced entry (other feature's name + path) must not lend its name."""
    fdir = ctx / "features"
    record = _bare_feature(fdir, "maintenance")
    before = record.read_bytes()
    _old_index(
        fdir,
        [
            {
                "feature_id": "maintenance",
                "name": "Technical-debt ledger",
                "path": "features/debt-ledger/",
            }
        ],
    )

    result = rebuild_index(ctx)

    assert record.read_bytes() == before
    assert result.backfilled == ()
    assert _read_index(fdir)["features"][0]["name"] == "maintenance"


@pytest.mark.unit
def test_backfill_ignores_entries_without_feature_id_and_says_so(ctx: Path) -> None:
    fdir = ctx / "features"
    record = _bare_feature(fdir, "alpha")
    before = record.read_bytes()
    _old_index(fdir, [{"name": "Orphan", "path": "features/alpha/"}])

    result = rebuild_index(ctx)

    assert record.read_bytes() == before
    assert any("without feature_id" in w for w in result.warnings)


@pytest.mark.unit
def test_backfill_is_a_one_time_migration(ctx: Path) -> None:
    fdir = ctx / "features"
    _bare_feature(fdir, "alpha")
    _old_index(fdir, [{"feature_id": "alpha", "name": "Curated"}])
    rebuild_index(ctx)

    again = rebuild_index(ctx)

    assert again.backfilled == ()
    assert again.changed is False


@pytest.mark.unit
def test_refresh_creates_a_missing_index_json(ctx: Path) -> None:
    """`check` says "run refresh-indexes" for a missing INDEX.json: it must work."""
    fdir = ctx / "features"
    _write_feature(fdir, "alpha")
    assert not (fdir / "INDEX.json").exists()

    refresh_features_index_md(fdir)

    assert [e["feature_id"] for e in _read_index(fdir)["features"]] == ["alpha"]
    assert "./alpha/" in (fdir / "INDEX.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_refresh_still_raises_when_there_is_nothing_to_index(ctx: Path) -> None:
    """No INDEX.json and no feature records: no scaffolding, nothing to refresh."""
    fdir = ctx / "features"
    (fdir / "symbol-graph.parts").mkdir()

    with pytest.raises(FileNotFoundError):
        refresh_features_index_md(fdir)

    assert not (fdir / "INDEX.json").exists()
