"""Structural plan-time lint: ``lint_items`` and the deferred exemption in ``live_items``."""

from __future__ import annotations

import pytest

from dummyindex.context.domains.buildloop.checklist import parse_checklist
from dummyindex.context.domains.buildloop.checklist_lint import (
    lint_items,
    live_items,
)


def _items(tmp_path, body: str):
    path = tmp_path / "checklist.md"
    path.write_text(body, encoding="utf-8")
    return parse_checklist(path)


def _problems(items) -> list[str]:
    return [problem for _, problem in lint_items(items)]


@pytest.mark.unit
def test_live_items_exempts_deferred(tmp_path):
    items = _items(
        tmp_path,
        "- [ ] Live test against production <!-- deferred: needs prod credentials -->\n",
    )
    assert live_items(items) == ()


@pytest.mark.unit
def test_live_items_still_flags_untyped_live_step(tmp_path):
    items = _items(tmp_path, "- [ ] Live test against production\n")
    assert [it.index for it in live_items(items)] == [0]


@pytest.mark.unit
def test_gate_item_is_a_problem(tmp_path):
    items = _items(tmp_path, "- [ ] **GATE** Decide X <!-- check: true -->\n")
    assert len(lint_items(items)) == 1
    assert "GATE" in _problems(items)[0]


@pytest.mark.unit
def test_auto_item_without_check_is_a_problem(tmp_path):
    items = _items(tmp_path, "- [ ] Add parser\n")
    assert _problems(items) == ["auto item has no <!-- check: <command> -->"]


@pytest.mark.unit
def test_auto_item_with_check_is_clean(tmp_path):
    items = _items(tmp_path, "- [ ] Add parser <!-- check: pytest -q -->\n")
    assert lint_items(items) == ()


@pytest.mark.unit
def test_auto_live_step_is_a_problem(tmp_path):
    items = _items(
        tmp_path,
        "- [ ] Live test against production <!-- check: pytest -q -->\n",
    )
    problems = _problems(items)
    assert len(problems) == 1
    assert "deferred" in problems[0]


@pytest.mark.unit
def test_live_ok_opt_out_is_clean(tmp_path):
    items = _items(
        tmp_path,
        "- [ ] Live test against production <!-- live-ok: reads only --> "
        "<!-- check: pytest -q -->\n",
    )
    assert lint_items(items) == ()


@pytest.mark.unit
def test_empty_deferred_marker_is_an_open_auto_item(tmp_path):
    # An empty marker is not a deferral: it lints as an open item with no check.
    items = _items(tmp_path, "- [ ] Publish wheel <!-- deferred:  -->\n")
    assert _problems(items) == ["auto item has no <!-- check: <command> -->"]


@pytest.mark.unit
def test_deferred_item_citing_proposals_path_is_a_problem(tmp_path):
    items = _items(
        tmp_path,
        "- [ ] Check .context/proposals/old/spec.md <!-- deferred: needs human -->\n",
    )
    problems = _problems(items)
    assert len(problems) == 1
    assert "cites" in problems[0]


@pytest.mark.unit
def test_deferred_item_with_reason_is_clean(tmp_path):
    items = _items(
        tmp_path,
        "- [ ] Publish wheel <!-- deferred: needs registry login -->\n",
    )
    assert lint_items(items) == ()


@pytest.mark.unit
def test_ticked_items_are_never_reported(tmp_path):
    items = _items(
        tmp_path,
        "- [x] **GATE** Old decision\n- [x] Add parser\n",
    )
    assert lint_items(items) == ()


@pytest.mark.unit
def test_typed_clean_checklist_passes(tmp_path):
    items = _items(
        tmp_path,
        "## Wave 1 — build\n"
        "- [ ] Add parser <!-- check: pytest tests/x.py -q -->\n"
        "- [ ] Publish wheel <!-- deferred: needs registry login -->\n",
    )
    assert lint_items(items) == ()
