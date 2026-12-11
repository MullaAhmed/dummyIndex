"""The removed ``evolve`` verb answers old callers with a notice and exit 0."""

from __future__ import annotations

import pytest

from dummyindex.context.cli import _evolve_removed, dispatch

_NOTICE = "evolve: removed; nothing to do"


@pytest.mark.unit
@pytest.mark.parametrize("args", [[], ["learning", "--next"]])
def test_handler_prints_notice_and_returns_zero(
    args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert _evolve_removed(args) == 0
    assert _NOTICE in capsys.readouterr().out


@pytest.mark.unit
@pytest.mark.parametrize("args", [[], ["learning", "--next"]])
def test_dispatch_routes_the_verb_to_the_notice(
    args: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert dispatch(["evolve", *args]) == 0
    assert _NOTICE in capsys.readouterr().out


@pytest.mark.unit
def test_dispatch_help_says_the_verb_is_removed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert dispatch(["evolve", "--help"]) == 0
    out = capsys.readouterr().out
    assert "evolve" in out
    assert "removed" in out
