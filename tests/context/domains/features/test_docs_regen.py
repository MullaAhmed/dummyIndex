"""`docs.md` is regenerable and its linker skips generic symbol names.

Audit: 59% of links dead, 19 titles still `community-N` (write-once output) and
242 of 291 links matched only a generic symbol (`run`, `to_dict`, `models.py`).
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from dummyindex.context.domains.features.docs import (
    _doc_matches_feature,
    regenerate_feature_docs,
)
from dummyindex.context.domains.features.models import Feature
from dummyindex.context.domains.source_docs import DocCatalog, DocEntry, write_catalog


def _feature(
    fid: str = "auth",
    name: str = "Auth",
    files: tuple[str, ...] = ("app/auth.py",),
    members: tuple[str, ...] = (),
) -> Feature:
    return Feature(
        feature_id=fid,
        kind="community",
        name=name,
        summary=None,
        members=members,
        files=files,
        entry_points=(),
        flow_ids=(),
    )


def _doc(path: str = "docs/x.md", title: str = "Notes") -> DocEntry:
    return DocEntry(
        path=path,
        abs_path=f"/nowhere/{path}",
        doc_type="markdown",
        title=title,
        headings=(title,),
        sha256="x",
        size_bytes=1,
        mtime=0.0,
        age_delta_seconds=None,
        age_bucket="fresh",
        referenced_count=1,
        broken_refs=(),
        broken_ratio=0.0,
        confidence="high",
        is_external=False,
        source_root="/nowhere",
    )


# --- linker precision (715b8628)


@pytest.mark.unit
def test_prefix_of_longer_identifier_does_not_match() -> None:
    """`` `run `` used to hit `` `runner `` (prefix match)."""
    reason = _doc_matches_feature(
        _doc(), "see `runner` and `run_all`", set(), {"run"}, _feature()
    )
    assert "symbol:" not in reason


@pytest.mark.unit
def test_closed_backtick_and_call_forms_match() -> None:
    assert "symbol:login" in _doc_matches_feature(
        _doc(), "calls `login` here", set(), {"login"}, _feature()
    )
    assert "symbol:login" in _doc_matches_feature(
        _doc(), "calls `login()` here", set(), {"login"}, _feature()
    )
    assert "symbol:login" in _doc_matches_feature(
        _doc(), "calls `login(user)` here", set(), {"login"}, _feature()
    )


@pytest.mark.unit
@pytest.mark.parametrize("name", ["__init__", "__repr__", "models.py", "config.json"])
def test_dunders_and_file_names_never_match(name: str) -> None:
    reason = _doc_matches_feature(
        _doc(), f"mentions `{name}` often", set(), {name}, _feature()
    )
    assert "symbol:" not in reason


# --- regeneration (cc1b7ca0)


def _context(tmp_path: Path) -> tuple[Path, Path]:
    """Repo with two features, one doc catalogued, a symbols map."""
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    ctx = repo / ".context"
    (ctx / "map").mkdir(parents=True)
    symbols = [
        {"symbol_id": "s_login", "name": "login", "path": "app/auth.py"},
        {"symbol_id": "s_run_a", "name": "run", "path": "app/auth.py"},
        {"symbol_id": "s_run_b", "name": "run", "path": "app/billing.py"},
        {"symbol_id": "s_pay", "name": "pay", "path": "app/billing.py"},
    ]
    (ctx / "map" / "symbols.json").write_text(
        json.dumps({"schema_version": 1, "symbols": symbols}), encoding="utf-8"
    )
    fdir = ctx / "features"
    for fid, name, files, members in (
        ("auth", "Authentication", ["app/auth.py"], ["s_login", "s_run_a"]),
        ("billing", "Billing", ["app/billing.py"], ["s_run_b", "s_pay"]),
    ):
        d = fdir / fid
        d.mkdir(parents=True)
        (d / "feature.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "feature_id": fid,
                    "kind": "community",
                    "name": name,
                    "summary": None,
                    "members": members,
                    "files": files,
                    "entry_points": [],
                    "flow_ids": [],
                    "confidence": "INFERRED",
                }
            ),
            encoding="utf-8",
        )
    doc = repo / "docs" / "guide.md"
    doc.write_text(
        "# Guide\n\nCall `login()` then `run()`. Billing uses `pay`.\n",
        encoding="utf-8",
    )
    entry = _doc("docs/guide.md", "Guide")
    entry = dataclasses.replace(entry, abs_path=str(doc))
    write_catalog(
        ctx,
        DocCatalog(
            schema_version=1,
            generated_at="2026-01-01T00:00:00Z",
            repo_root=str(repo),
            docs=(entry,),
        ),
    )
    return repo, ctx


@pytest.mark.unit
def test_regen_uses_current_feature_name_and_skips_shared_symbols(
    tmp_path: Path,
) -> None:
    _, ctx = _context(tmp_path)
    stale = ctx / "features" / "auth" / "docs.md"
    stale.write_text("# Existing docs that touch `community-3`\n", encoding="utf-8")

    result = regenerate_feature_docs(ctx)

    body = stale.read_text(encoding="utf-8")
    assert "Authentication" in body
    assert "community-3" not in body
    assert "symbol:login" in body
    assert "symbol:run" not in body  # `run` is defined in two features
    assert "features/auth/docs.md" in result.written


@pytest.mark.unit
def test_regen_removes_docs_md_when_no_match_remains(tmp_path: Path) -> None:
    _, ctx = _context(tmp_path)
    orphan = ctx / "features" / "billing" / "docs.md"
    # billing only matches via `pay`, which is unique -> keep first.
    regenerate_feature_docs(ctx)
    assert orphan.is_file()
    # Doc no longer mentions `pay`: the stale file must go.
    (ctx.parent / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")

    result = regenerate_feature_docs(ctx)

    assert not orphan.exists()
    assert "features/billing/docs.md" in result.removed


@pytest.mark.unit
def test_regen_finds_docs_by_repo_path_when_abs_path_is_stale(tmp_path: Path) -> None:
    """The committed catalog names another worktree in `abs_path`."""
    _, ctx = _context(tmp_path)
    index = ctx / "source-docs" / "INDEX.json"
    payload = json.loads(index.read_text(encoding="utf-8"))
    for d in payload["docs"]:
        d["abs_path"] = "D:\\other.worktrees\\gone\\" + d["path"]
    index.write_text(json.dumps(payload), encoding="utf-8")

    regenerate_feature_docs(ctx)

    assert "symbol:login" in (ctx / "features" / "auth" / "docs.md").read_text("utf-8")


@pytest.mark.unit
def test_regen_prefers_repo_path_over_a_live_stale_abs_path(tmp_path: Path) -> None:
    """A real file at the old `abs_path` must not shadow the repo copy."""
    repo, ctx = _context(tmp_path)
    elsewhere = tmp_path / "elsewhere.md"
    elsewhere.write_text("# Other\n\nNothing relevant.\n", encoding="utf-8")
    index = ctx / "source-docs" / "INDEX.json"
    payload = json.loads(index.read_text(encoding="utf-8"))
    for d in payload["docs"]:
        d["abs_path"] = str(elsewhere)
    index.write_text(json.dumps(payload), encoding="utf-8")

    regenerate_feature_docs(ctx)

    assert "symbol:login" in (ctx / "features" / "auth" / "docs.md").read_text("utf-8")


@pytest.mark.unit
def test_regen_skips_catalog_docs_missing_on_disk(tmp_path: Path) -> None:
    repo, ctx = _context(tmp_path)
    (repo / "docs" / "guide.md").unlink()

    regenerate_feature_docs(ctx)

    assert not (ctx / "features" / "auth" / "docs.md").exists()


@pytest.mark.unit
def test_regen_without_catalog_removes_stale_docs_md(tmp_path: Path) -> None:
    _, ctx = _context(tmp_path)
    regenerate_feature_docs(ctx)
    assert (ctx / "features" / "auth" / "docs.md").is_file()
    for p in ctx.glob("source-docs/*"):
        p.unlink()

    result = regenerate_feature_docs(ctx)

    assert not (ctx / "features" / "auth" / "docs.md").exists()
    assert "features/auth/docs.md" in result.removed


@pytest.mark.unit
def test_regen_dry_run_writes_nothing(tmp_path: Path) -> None:
    _, ctx = _context(tmp_path)
    stale = ctx / "features" / "auth" / "docs.md"
    stale.write_text("old\n", encoding="utf-8")

    result = regenerate_feature_docs(ctx, write=False)

    assert stale.read_text(encoding="utf-8") == "old\n"
    assert "features/auth/docs.md" in result.written


@pytest.mark.unit
def test_regen_is_deterministic(tmp_path: Path) -> None:
    _, ctx = _context(tmp_path)
    regenerate_feature_docs(ctx)
    first = (ctx / "features" / "auth" / "docs.md").read_bytes()
    regenerate_feature_docs(ctx)
    assert (ctx / "features" / "auth" / "docs.md").read_bytes() == first
