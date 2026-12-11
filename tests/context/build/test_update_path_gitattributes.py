"""Lane C T1: linguist paths and the stamp-fix command in upgrade messages."""

from __future__ import annotations

import pytest

from dummyindex.context.build import upgrade

pytestmark = pytest.mark.unit


def test_linguist_generated_paths_follow_managed_rules() -> None:
    assert upgrade.linguist_generated_paths() == (
        "tree.json",
        "map/files.json",
        "map/symbols.json",
        "features/symbol-graph.json",
        "features/symbol-graph.parts/*.json",
        "coverage.json",
        "features/graph.json",
        "features/graph.html",
    )


def test_stamp_failure_line_names_upgrade_command() -> None:
    lines = upgrade.format_migration_report(
        upgrade.LayoutMigration(), (("a", "e"),)
    )
    assert "version stamp not advanced" in lines[0]
    assert "`dummyindex context upgrade`" in lines[0]
