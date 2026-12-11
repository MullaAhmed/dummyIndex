"""Build skill defers blocked and tool-failed items instead of stopping."""

from __future__ import annotations

from pathlib import Path

import pytest

_SKILLS_DIR = Path(__file__).resolve().parents[1] / "dummyindex" / "skills"


def _build_skill() -> str:
    return (_SKILLS_DIR / "build" / "SKILL.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_build_skill_teaches_defer_for_blocked_items() -> None:
    text = _build_skill()
    assert "--defer" in text
    assert "deferred" in text


@pytest.mark.unit
def test_build_skill_keeps_no_substitution_rule() -> None:
    text = _build_skill()
    assert "Substitution is a build failure" in text
    assert "defer it" in text


@pytest.mark.unit
def test_build_skill_says_the_cli_runs_the_declared_check() -> None:
    text = _build_skill()
    assert "the CLI runs" in text
    assert "--check-timeout" in text
    assert '"exit_code": 0' not in text
    assert "drops the marker" in text


@pytest.mark.unit
def test_build_skill_gate_goes_to_decisions_model() -> None:
    text = _build_skill()
    assert "GATE" in text
    assert "decisions" in text
    assert "never dispatch" in text


@pytest.mark.unit
def test_build_skill_closeout_carries_deferred_items() -> None:
    text = _build_skill()
    assert "pending_verification" in text


@pytest.mark.unit
def test_build_skill_drops_stop_and_ask_wording() -> None:
    text = _build_skill()
    assert "leave the item **unticked**, **STOP**" not in text
    assert "a decision the user must make" not in text


@pytest.mark.unit
def test_build_skill_takes_the_only_open_proposal_without_asking() -> None:
    text = " ".join(_build_skill().split())
    assert "list `.context/proposals/` and ask" not in text
    assert "take the only `in_progress` proposal" in text
    assert "Ask only when this picks no single proposal" in text


@pytest.mark.unit
def test_build_skill_applies_a_learning_patch_without_waiting() -> None:
    text = _build_skill()
    assert "Show the old→new intent, do not wait" in text
