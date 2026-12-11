"""Word budget covers curated growing families; oversize docs cannot self-grandfather.

Disposable families (proposals, audits, council scratch) are left to the GC and the
style ratchet. Generated docs carry no entry: a rebuild rewrites them, and a ratchet
only a human can raise would block every refresh.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dummyindex.context.domains.docbudget import (
    BudgetGroup,
    check,
    reseed,
    scan,
    update_ratchet,
)
from dummyindex.context.domains.docbudget.constants import (
    CONTEXT_CEILING,
    SKILLS_CEILING,
)

pytestmark = pytest.mark.unit

SUPPORTING = ".context/features/equip/supporting.md"
FLOW = ".context/features/equip/flows/apply.md"
NAMING = ".context/conventions/naming.md"
SKILL = "dummyindex/skills/a/SKILL.md"


def _write(root: Path, rel: str, words: int) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(" ".join(["w"] * words) + "\n", encoding="utf-8")


def test_scan_covers_supporting_and_flow_docs(tmp_path: Path) -> None:
    _write(tmp_path, SUPPORTING, 5)
    _write(tmp_path, FLOW, 6)
    assert scan(tmp_path, BudgetGroup.CONTEXT) == {FLOW: 6, SUPPORTING: 5}


def test_scan_leaves_disposable_and_template_families_out(tmp_path: Path) -> None:
    for rel in (
        ".context/proposals/p/spec.md",
        ".context/audits/a/report.md",
        ".context/features/f/council/01-dev-draft.md",
        ".context/playbooks/add-feature.md",
    ):
        _write(tmp_path, rel, 9)
    assert scan(tmp_path, BudgetGroup.CONTEXT) == {}


def test_generated_naming_doc_carries_no_entry(tmp_path: Path) -> None:
    _write(tmp_path, NAMING, CONTEXT_CEILING + 100)
    _write(tmp_path, ".context/conventions/testing.md", 4)
    assert list(scan(tmp_path, BudgetGroup.CONTEXT)) == [".context/conventions/testing.md"]
    assert check(tmp_path, {}) == ()


def test_grown_supporting_doc_is_flagged(tmp_path: Path) -> None:
    _write(tmp_path, SUPPORTING, 12)
    (violation,) = check(tmp_path, {SUPPORTING: 10})
    assert (violation.path, violation.words, violation.recorded) == (SUPPORTING, 12, 10)


def test_update_does_not_seed_unrecorded_doc_over_ceiling(tmp_path: Path) -> None:
    _write(tmp_path, SUPPORTING, CONTEXT_CEILING + 50)
    _write(tmp_path, FLOW, 7)
    result = update_ratchet(tmp_path, {})
    assert result.ratchet == {FLOW: 7}
    (refused,) = result.refused
    assert (refused.path, refused.words, refused.limit, refused.recorded) == (
        SUPPORTING,
        CONTEXT_CEILING + 50,
        CONTEXT_CEILING,
        None,
    )
    assert [v.path for v in check(tmp_path, result.ratchet)] == [SUPPORTING]


def test_update_keeps_and_lowers_existing_oversize_entry(tmp_path: Path) -> None:
    _write(tmp_path, SUPPORTING, CONTEXT_CEILING + 50)
    kept = update_ratchet(tmp_path, {SUPPORTING: CONTEXT_CEILING + 80})
    assert kept.ratchet == {SUPPORTING: CONTEXT_CEILING + 50}
    assert kept.lowered == (SUPPORTING,) and kept.refused == ()
    grown = update_ratchet(tmp_path, {SUPPORTING: CONTEXT_CEILING + 10})
    assert grown.ratchet == {SUPPORTING: CONTEXT_CEILING + 10}
    assert [v.path for v in grown.refused] == [SUPPORTING]


def test_skills_group_also_refuses_oversize_seed(tmp_path: Path) -> None:
    _write(tmp_path, SKILL, SKILLS_CEILING + 5)
    result = update_ratchet(tmp_path, {}, BudgetGroup.SKILLS)
    assert result.ratchet == {}
    assert [v.path for v in result.refused] == [SKILL]


def test_style_group_still_seeds_existing_violations(tmp_path: Path) -> None:
    doc = tmp_path / ".context/conventions/a.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("It's ready.\n", encoding="utf-8")
    result = update_ratchet(tmp_path, {}, BudgetGroup.STYLE)
    assert result.ratchet == {".context/conventions/a.md": 1}
    assert result.refused == ()


def test_reseed_is_the_deliberate_raise_path(tmp_path: Path) -> None:
    _write(tmp_path, SUPPORTING, CONTEXT_CEILING + 50)
    ratchet = reseed({}, tmp_path, [SUPPORTING], BudgetGroup.CONTEXT)
    assert ratchet == {SUPPORTING: CONTEXT_CEILING + 50}
    assert check(tmp_path, ratchet) == ()
