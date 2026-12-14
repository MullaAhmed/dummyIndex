"""Deferred checklist items: kind, markers, open/deferred predicates, defer_item."""

from __future__ import annotations

import pytest

from dummyindex.context.domains.buildloop import BuildLoopError
from dummyindex.context.domains.buildloop.checklist import (
    defer_item,
    deferred_items,
    flip_item,
    next_wave,
    open_items,
    parse_checklist,
)
from dummyindex.context.domains.buildloop.models import ItemKind


def _write(tmp_path, body: str):
    path = tmp_path / ".context" / "proposals" / "work" / "checklist.md"
    path.parent.mkdir(parents=True)
    path.write_text(body, encoding="utf-8")
    return path


@pytest.mark.unit
def test_untyped_item_is_auto_without_check(tmp_path):
    path = _write(tmp_path, "- [ ] Add parser\n")
    (item,) = parse_checklist(path)
    assert item.kind is ItemKind.AUTO
    assert item.check is None
    assert item.defer_reason is None


@pytest.mark.unit
def test_check_marker_is_parsed_and_stays_in_text(tmp_path):
    path = _write(
        tmp_path,
        "- [ ] Add parser <!-- check: .venv/Scripts/python -m pytest tests/x.py -q -->\n",
    )
    (item,) = parse_checklist(path)
    assert item.check == ".venv/Scripts/python -m pytest tests/x.py -q"
    assert "<!-- check:" in item.text
    assert item.kind is ItemKind.AUTO


@pytest.mark.unit
def test_deferred_marker_sets_kind_and_reason(tmp_path):
    path = _write(tmp_path, "- [ ] Publish wheel <!-- deferred: needs registry login -->\n")
    (item,) = parse_checklist(path)
    assert item.kind is ItemKind.DEFERRED
    assert item.defer_reason == "needs registry login"


@pytest.mark.unit
def test_via_tag_is_found_after_a_marker(tmp_path):
    path = _write(
        tmp_path,
        "- [ ] Review diff — via /code-review <!-- check: git diff --stat -->\n",
    )
    (item,) = parse_checklist(path)
    assert item.via == "/code-review"


@pytest.mark.unit
def test_gate_item_stays_auto_and_gate(tmp_path):
    path = _write(tmp_path, "- [ ] **GATE** Decide X\n")
    (item,) = parse_checklist(path)
    assert item.gate is True
    assert item.kind is ItemKind.AUTO


@pytest.mark.unit
def test_next_wave_skips_deferred_and_advances(tmp_path):
    path = _write(
        tmp_path,
        "## Wave 1 — first\n"
        "- [ ] D <!-- deferred: needs a human -->\n"
        "- [ ] A\n"
        "## Wave 2 — second\n"
        "- [ ] B\n",
    )
    items = parse_checklist(path)
    assert [it.text for it in next_wave(items)] == ["A"]
    flip_item(path, "A")
    assert [it.text for it in next_wave(parse_checklist(path))] == ["B"]


@pytest.mark.unit
def test_wave_with_only_deferred_items_does_not_block(tmp_path):
    path = _write(
        tmp_path,
        "## Wave 1 — first\n"
        "- [ ] D <!-- deferred: needs a human -->\n"
        "## Wave 2 — second\n"
        "- [ ] B\n",
    )
    assert [it.text for it in next_wave(parse_checklist(path))] == ["B"]


@pytest.mark.unit
def test_only_deferred_and_ticked_left_gives_empty_frontier(tmp_path):
    path = _write(
        tmp_path,
        "- [x] Done\n- [ ] D <!-- deferred: needs a human -->\n",
    )
    assert next_wave(parse_checklist(path)) == ()


@pytest.mark.unit
def test_open_and_deferred_split_a_mixed_checklist(tmp_path):
    path = _write(
        tmp_path,
        "- [x] Done\n"
        "- [ ] Open <!-- check: true -->\n"
        "- [ ] Later <!-- deferred: needs prod -->\n",
    )
    items = parse_checklist(path)
    assert [it.text for it in open_items(items)] == [
        "Open <!-- check: true -->"
    ]
    assert [it.defer_reason for it in deferred_items(items)] == ["needs prod"]


@pytest.mark.unit
def test_defer_item_keeps_id_box_and_is_idempotent(tmp_path):
    path = _write(tmp_path, "- [ ] Live step\n- [ ] Build parser\n")
    before = parse_checklist(path)[0].item_id

    deferred = defer_item(path, before, "needs paid API")
    assert deferred.kind is ItemKind.DEFERRED
    assert deferred.defer_reason == "needs paid API"

    reparsed = parse_checklist(path)
    assert reparsed[0].item_id == before
    assert reparsed[0].done is False
    assert reparsed[0].kind is ItemKind.DEFERRED
    text = path.read_text(encoding="utf-8").splitlines()[0]
    assert text == "- [ ] Live step <!-- deferred: needs paid API -->"

    snapshot = path.read_bytes()
    defer_item(path, before, "needs paid API")
    assert path.read_bytes() == snapshot


@pytest.mark.unit
def test_defer_item_keeps_explicit_task_id(tmp_path):
    path = _write(tmp_path, "- [ ] Live step <!-- task:t1 -->\n")
    defer_item(path, "t1", "needs prod")
    (item,) = parse_checklist(path)
    assert item.item_id == "t1"
    assert item.kind is ItemKind.DEFERRED


@pytest.mark.unit
@pytest.mark.parametrize(
    "reason",
    ["", "   ", "bad --> reason"],
)
def test_defer_item_refuses_bad_reason(tmp_path, reason):
    path = _write(tmp_path, "- [ ] Live step\n")
    with pytest.raises(BuildLoopError):
        defer_item(path, 0, reason)


@pytest.mark.unit
def test_defer_item_refuses_ticked_item(tmp_path):
    path = _write(tmp_path, "- [x] Done\n")
    with pytest.raises(BuildLoopError):
        defer_item(path, 0, "needs prod")


@pytest.mark.unit
def test_flip_item_ticks_a_deferred_item(tmp_path):
    path = _write(tmp_path, "- [ ] Live step <!-- deferred: needs prod -->\n")
    flip_item(path, 0)
    (item,) = parse_checklist(path)
    assert item.done is True


@pytest.mark.unit
def test_flip_item_refuses_open_item_that_declares_a_check(tmp_path):
    path = _write(tmp_path, "- [ ] Add parser <!-- check: pytest -q -->\n")
    with pytest.raises(BuildLoopError, match="declares a check"):
        flip_item(path, 0)
    assert parse_checklist(path)[0].done is False


@pytest.mark.unit
def test_flip_item_on_ticked_item_with_check_is_idempotent(tmp_path):
    path = _write(tmp_path, "- [x] Add parser <!-- check: pytest -q -->\n")
    item = flip_item(path, 0)
    assert item.done is True
