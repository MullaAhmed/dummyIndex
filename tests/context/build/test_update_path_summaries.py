"""Lane C T2: summary refresh drops dead sections and keeps PROJECT.md's version line."""

from __future__ import annotations

from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build import navigation_refresh
from dummyindex.context.build.meta import new_meta, write_meta

pytestmark = pytest.mark.unit


def test_refresh_drops_dead_sections_and_version_line(tmp_path: Path) -> None:
    path = tmp_path / "overview.md"
    path.write_text(
        "# p\n\n_Version 1.0_\n\n## At a glance\n\nold\n\n"
        "## Entry points\n\n- x\n\n## Notes\n\nmine\n",
        encoding="utf-8",
    )
    generated = "# p\n\n## At a glance\n\nnew\n"

    navigation_refresh._refresh_sections(
        path, generated, ("At a glance", "Entry points")
    )

    text = path.read_text(encoding="utf-8")
    assert "## Entry points" not in text
    assert "_Version" not in text
    assert "new" in text
    assert "## Notes\n\nmine" in text


def test_refresh_version_line_tracks_meta(tmp_path: Path) -> None:
    write_meta(tmp_path / "meta.json", new_meta(tmp_path, "0.40.0"))
    project = tmp_path / "PROJECT.md"
    project.write_text(
        "# p\n\n- **dummyIndex version:** 0.30.0\n", encoding="utf-8"
    )

    assert navigation_refresh.refresh_version_line(tmp_path) is True
    assert project.read_text(encoding="utf-8").endswith("0.40.0\n")
    assert navigation_refresh.refresh_version_line(tmp_path) is False


def test_refresh_version_line_without_project_md(tmp_path: Path) -> None:
    write_meta(tmp_path / "meta.json", new_meta(tmp_path, "0.40.0"))
    assert navigation_refresh.refresh_version_line(tmp_path) is False
