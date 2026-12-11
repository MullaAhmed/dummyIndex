"""Lane C: a hand-authored gc-context playbook survives the legacy overwrite."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.output.instructions import (
    generate_playbook_md,
    write_template_docs,
)

pytestmark = pytest.mark.unit

_LEDGER = "playbooks/ownership.json"


def _entries(ctx: Path) -> dict:
    return json.loads((ctx / _LEDGER).read_text(encoding="utf-8"))["playbooks"]


def test_legacy_gc_context_is_kept_and_recorded_as_edited(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "playbooks").mkdir(parents=True)
    hand = "# GC context\n\nhand-written repo text\n"
    (ctx / "playbooks/gc-context.md").write_text(hand, encoding="utf-8")

    result = write_template_docs(ctx)

    assert (ctx / "playbooks/gc-context.md").read_text(encoding="utf-8") == hand
    entry = _entries(ctx)["gc-context"]
    assert entry["edited"] is True
    assert any(n.startswith("playbooks/gc-context.md") for n in result.needs_rewrite)
    assert not any("gc-context" in line for line in result.replaced)


def test_gc_context_stays_kept_on_next_run_without_a_new_note(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "playbooks").mkdir(parents=True)
    (ctx / "playbooks/gc-context.md").write_text("hand\n", encoding="utf-8")
    write_template_docs(ctx)

    result = write_template_docs(ctx)

    assert (ctx / "playbooks/gc-context.md").read_text(encoding="utf-8") == "hand\n"
    assert not any(
        n.startswith("playbooks/gc-context.md") for n in result.needs_rewrite
    )


def test_legacy_gc_context_equal_to_template_is_not_noted(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "playbooks").mkdir(parents=True)
    (ctx / "playbooks/gc-context.md").write_text(
        generate_playbook_md("gc-context"), encoding="utf-8"
    )

    result = write_template_docs(ctx)

    assert result.needs_rewrite == ()
    assert "edited" not in _entries(ctx)["gc-context"]


def test_other_legacy_playbooks_are_still_overwritten(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "playbooks").mkdir(parents=True)
    (ctx / "playbooks/add-feature.md").write_text("old\n", encoding="utf-8")

    result = write_template_docs(ctx)

    assert (ctx / "playbooks/add-feature.md").read_text(
        encoding="utf-8"
    ) == generate_playbook_md("add-feature")
    assert any("add-feature.md" in line for line in result.replaced)


def test_gc_context_without_record_in_existing_ledger_is_kept(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    write_template_docs(ctx)
    data = json.loads((ctx / _LEDGER).read_text(encoding="utf-8"))
    del data["playbooks"]["gc-context"]
    (ctx / _LEDGER).write_text(json.dumps(data) + "\n", encoding="utf-8")
    (ctx / "playbooks/gc-context.md").write_text("hand\n", encoding="utf-8")

    write_template_docs(ctx)

    assert (ctx / "playbooks/gc-context.md").read_text(encoding="utf-8") == "hand\n"
