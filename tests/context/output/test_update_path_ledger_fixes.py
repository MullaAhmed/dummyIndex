"""Lane C fix round: malformed ledger entries, template-equal playbooks, ledger writes, legacy notices."""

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


def _ledger(ctx: Path) -> dict:
    return json.loads((ctx / _LEDGER).read_text(encoding="utf-8"))["playbooks"]


def _write_ledger(ctx: Path, playbooks: dict) -> None:
    (ctx / _LEDGER).write_text(
        json.dumps({"playbooks": playbooks}) + "\n", encoding="utf-8"
    )


def test_malformed_entry_keeps_file_and_reports_ledger(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    write_template_docs(ctx)
    (ctx / "playbooks/fix-bug.md").write_text("mine\n", encoding="utf-8")
    _write_ledger(ctx, {"fix-bug": "garbage"})

    result = write_template_docs(ctx)

    assert (ctx / "playbooks/fix-bug.md").read_text(encoding="utf-8") == "mine\n"
    assert any(note.startswith(_LEDGER) for note in result.needs_rewrite)


def test_malformed_entry_with_missing_file_is_written(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "playbooks").mkdir(parents=True)
    _write_ledger(ctx, {"fix-bug": "garbage"})

    result = write_template_docs(ctx)

    assert (ctx / "playbooks/fix-bug.md").read_text(
        encoding="utf-8"
    ) == generate_playbook_md("fix-bug")
    assert _ledger(ctx)["fix-bug"]["file"] == _ledger(ctx)["fix-bug"]["template"]
    assert result.needs_rewrite == ()


def test_playbook_equal_to_template_resets_its_entry(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    write_template_docs(ctx)
    _write_ledger(ctx, {"add-feature": {"file": "sha256:x", "template": "sha256:y"}})

    result = write_template_docs(ctx)

    assert result.needs_rewrite == ()
    entry = _ledger(ctx)["add-feature"]
    assert entry["file"] == entry["template"]


def test_unchanged_ledger_is_not_rewritten(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    write_template_docs(ctx)

    result = write_template_docs(ctx)

    assert _LEDGER not in result.written


def test_legacy_replacement_is_announced(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "playbooks").mkdir(parents=True)
    (ctx / "playbooks/add-feature.md").write_text("old\n", encoding="utf-8")

    result = write_template_docs(ctx)

    assert (
        "replaced playbooks/add-feature.md with the template (no ownership record); "
        "old text is in git"
    ) in result.replaced
    assert all("fix-bug" not in line for line in result.replaced)


def test_legacy_identical_playbook_is_not_announced(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "playbooks").mkdir(parents=True)
    (ctx / "playbooks/add-feature.md").write_text(
        generate_playbook_md("add-feature"), encoding="utf-8"
    )

    result = write_template_docs(ctx)

    assert result.replaced == ()
