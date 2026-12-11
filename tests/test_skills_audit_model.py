"""The audit skill takes the configured model and asks only when none is set."""

from __future__ import annotations

from pathlib import Path

import pytest

_SKILL = (
    Path(__file__).resolve().parents[1] / "dummyindex" / "skills" / "audit" / "SKILL.md"
)


@pytest.mark.unit
def test_audit_skill_asks_for_a_model_only_when_the_cli_needs_one() -> None:
    text = " ".join(_SKILL.read_text(encoding="utf-8").split())
    assert "Never choose one silently" not in text
    assert "pass `--model` only when the user names one" in text
    assert "only when it reports `a model is required`" in text
    assert "Tell the user the model" in text
