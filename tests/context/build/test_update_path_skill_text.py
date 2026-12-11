"""Lane C T10: the update skill names the failure strings the CLI prints."""

from __future__ import annotations

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build.context_upgrade import STAMP_HELD_WARNING
from dummyindex.context.build.upgrade import LayoutMigration, format_migration_report
from tests.paths import REPO_ROOT

pytestmark = pytest.mark.unit

_SKILL = REPO_ROOT / "dummyindex/skills/update/SKILL.md"


def test_skill_names_the_cli_failure_strings() -> None:
    text = _SKILL.read_text(encoding="utf-8")

    assert "version stamp not advanced" in text
    assert STAMP_HELD_WARNING.split(":")[0] in text
    assert "dummyindex context upgrade" in text
    assert "needs rewrite:" in text


def test_skill_and_cli_agree_on_the_stamp_failure_line() -> None:
    line = format_migration_report(LayoutMigration(), (("a", "e"),))[0]
    assert "version stamp not advanced" in line
