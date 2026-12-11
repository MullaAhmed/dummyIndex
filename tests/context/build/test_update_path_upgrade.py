"""Lane C T7: version-keyed migrations, needs-rewrite notes, and the project version line."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build import context_upgrade
from dummyindex.context.build.context_upgrade import (
    STAMP_HELD_WARNING,
    ContextMigration,
    pending_migrations,
    upgrade_project,
)
from dummyindex.context.build.enriched_refresh import RefreshResult
from dummyindex.context.build.meta import new_meta, read_meta, write_meta
from dummyindex.context.versioning import parse_version

pytestmark = pytest.mark.unit


def _runner():
    def run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 1, "", "")

    return run


def _project(root: Path, stamp: str = "0.30.0") -> Path:
    context_dir = root / ".context"
    context_dir.mkdir(parents=True)
    write_meta(context_dir / "meta.json", new_meta(root, stamp))
    (context_dir / "features").mkdir()
    (context_dir / "features" / "INDEX.json").write_text(
        '{"features": []}\n', encoding="utf-8"
    )
    return context_dir


def _refresh(context_dir: Path, **kwargs) -> RefreshResult:
    return RefreshResult(context_dir=context_dir, written=(), **kwargs)


def _m(version: str, calls: list[str], *, fail: bool = False) -> ContextMigration:
    def apply(_context_dir: Path) -> bool:
        calls.append(version)
        if fail:
            raise RuntimeError("migration boom")
        return True

    return ContextMigration(
        name=f"m{version}", introduced_in=version, note=f"note {version}", apply=apply
    )


def test_only_in_range_migration_runs(tmp_path: Path, monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(
        context_upgrade,
        "CONTEXT_MIGRATIONS",
        (_m("0.20.0", calls), _m("0.35.0", calls), _m("0.41.0", calls)),
    )
    context_dir = _project(tmp_path)

    report = upgrade_project(
        tmp_path,
        package_version="0.40.0",
        refresh=_refresh(context_dir),
        runner=_runner(),
    )

    assert calls == ["0.35.0"]
    assert "note 0.35.0" in report.needs_rewrite
    assert "needs rewrite: note 0.35.0" in report.warnings


def test_failed_migration_holds_stamp(tmp_path: Path, monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(
        context_upgrade, "CONTEXT_MIGRATIONS", (_m("0.35.0", calls, fail=True),)
    )
    context_dir = _project(tmp_path)

    report = upgrade_project(
        tmp_path,
        package_version="0.40.0",
        refresh=_refresh(context_dir),
        runner=_runner(),
    )

    assert read_meta(context_dir / "meta.json").dummyindex_version == "0.30.0"
    assert STAMP_HELD_WARNING in report.warnings
    assert any("migration" in err for err in report.errors)


def test_refresh_needs_rewrite_is_reported(tmp_path: Path) -> None:
    context_dir = _project(tmp_path)

    report = upgrade_project(
        tmp_path,
        package_version="0.40.0",
        refresh=_refresh(context_dir, needs_rewrite=("playbooks/x.md: k",)),
        runner=_runner(),
    )

    assert "playbooks/x.md: k" in report.needs_rewrite


def test_clean_run_moves_project_version_line(tmp_path: Path) -> None:
    context_dir = _project(tmp_path)
    project = context_dir / "PROJECT.md"
    project.write_text("# p\n\n- **dummyIndex version:** 0.30.0\n", encoding="utf-8")

    report = upgrade_project(
        tmp_path,
        package_version="0.40.0",
        refresh=_refresh(context_dir),
        runner=_runner(),
    )

    assert report.stamp_advanced is True
    assert project.read_text(encoding="utf-8").endswith("0.40.0\n")


def test_registry_is_sorted_and_parses() -> None:
    versions = [m.introduced_in for m in context_upgrade.CONTEXT_MIGRATIONS]
    assert all(parse_version(v) is not None for v in versions)
    keys = [parse_version(v) for v in versions]
    assert keys == sorted(keys)


def test_unknown_stamp_runs_all_in_range() -> None:
    migration = _m("0.35.0", [])
    assert pending_migrations("garbage", "0.40.0", (migration,)) == (migration,)
