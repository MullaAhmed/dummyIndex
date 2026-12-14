"""Lane C T4: template-owned docs are rewritten unless a person edited them."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)
from dummyindex.context.build.upgrade import linguist_generated_paths
from dummyindex.context.domains.features.render import _how_to_navigate_md
from dummyindex.context.output import instructions
from dummyindex.context.output.instructions import (
    PLAYBOOK_IDS,
    generate_how_to_use_md,
    generate_playbook_md,
    write_template_docs,
)

pytestmark = pytest.mark.unit

_LEDGER = "playbooks/ownership.json"


def _ledger(ctx: Path) -> dict:
    return json.loads((ctx / _LEDGER).read_text(encoding="utf-8"))["playbooks"]


def _set_template_hash(ctx: Path, playbook: str, value: str) -> None:
    path = ctx / _LEDGER
    data = json.loads(path.read_text(encoding="utf-8"))
    data["playbooks"][playbook]["template"] = value
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def test_empty_dir_writes_every_template(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    ctx.mkdir()

    result = write_template_docs(ctx)

    assert "HOW_TO_USE.md" in result.written
    for playbook in PLAYBOOK_IDS:
        assert (ctx / f"playbooks/{playbook}.md").read_text(
            encoding="utf-8"
        ) == generate_playbook_md(playbook)
    assert not (ctx / "features/HOW_TO_NAVIGATE.md").exists()
    ledger = _ledger(ctx)
    assert set(ledger) == set(PLAYBOOK_IDS)
    for entry in ledger.values():
        assert entry["file"] == entry["template"]


def test_features_dir_gets_navigate_doc(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "features").mkdir(parents=True)

    write_template_docs(ctx)

    assert (ctx / "features/HOW_TO_NAVIGATE.md").read_text(
        encoding="utf-8"
    ) == _how_to_navigate_md()


def test_navigation_templates_are_replaced_without_an_ownership_record(
    tmp_path: Path,
) -> None:
    # Pure templates by contract: no ledger entry, an edit is replaced.
    ctx = tmp_path / ".context"
    (ctx / "features").mkdir(parents=True)
    (ctx / "HOW_TO_USE.md").write_text("edited\n", encoding="utf-8")
    (ctx / "features/HOW_TO_NAVIGATE.md").write_text("edited\n", encoding="utf-8")

    result = write_template_docs(ctx)

    assert (ctx / "HOW_TO_USE.md").read_text(
        encoding="utf-8"
    ) == generate_how_to_use_md()
    assert (ctx / "features/HOW_TO_NAVIGATE.md").read_text(
        encoding="utf-8"
    ) == _how_to_navigate_md()
    assert result.needs_rewrite == ()
    assert set(_ledger(ctx)) == set(PLAYBOOK_IDS)


def test_legacy_playbook_without_ledger_is_overwritten(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    (ctx / "playbooks").mkdir(parents=True)
    (ctx / "playbooks/add-feature.md").write_text("old\n", encoding="utf-8")

    result = write_template_docs(ctx)

    assert (ctx / "playbooks/add-feature.md").read_text(
        encoding="utf-8"
    ) == generate_playbook_md("add-feature")
    assert result.needs_rewrite == ()


def test_unedited_playbook_takes_new_template(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = tmp_path / ".context"
    write_template_docs(ctx)
    _set_template_hash(ctx, "add-feature", "sha256:old")
    monkeypatch.setitem(instructions._PLAYBOOK_BODIES, "add-feature", "new body\n")

    result = write_template_docs(ctx)

    assert (ctx / "playbooks/add-feature.md").read_text(
        encoding="utf-8"
    ) == "new body\n"
    assert result.needs_rewrite == ()


def test_edited_playbook_is_kept_and_reported_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = tmp_path / ".context"
    write_template_docs(ctx)
    (ctx / "playbooks/add-feature.md").write_text("mine\n", encoding="utf-8")
    monkeypatch.setitem(instructions._PLAYBOOK_BODIES, "add-feature", "new body\n")

    first = write_template_docs(ctx)

    assert (ctx / "playbooks/add-feature.md").read_text(encoding="utf-8") == "mine\n"
    assert len(first.needs_rewrite) == 1
    assert first.needs_rewrite[0].startswith("playbooks/add-feature.md")
    second = write_template_docs(ctx)
    assert second.needs_rewrite == ()


def test_crlf_copy_of_template_counts_as_unedited(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    write_template_docs(ctx)
    template = generate_playbook_md("add-feature")
    (ctx / "playbooks/add-feature.md").write_bytes(
        template.replace("\n", "\r\n").encode("utf-8")
    )

    result = write_template_docs(ctx)

    assert result.needs_rewrite == ()


def test_corrupt_ledger_keeps_edited_playbook(tmp_path: Path) -> None:
    ctx = tmp_path / ".context"
    write_template_docs(ctx)
    (ctx / "playbooks/add-feature.md").write_text("mine\n", encoding="utf-8")
    (ctx / _LEDGER).write_text("{", encoding="utf-8")

    result = write_template_docs(ctx)

    assert (ctx / "playbooks/add-feature.md").read_text(encoding="utf-8") == "mine\n"
    assert (ctx / _LEDGER).read_text(encoding="utf-8") == "{"
    assert any(note.startswith(_LEDGER) for note in result.needs_rewrite)


def test_how_to_use_lists_generated_paths_and_upgrade_command() -> None:
    text = generate_how_to_use_md()

    for path in linguist_generated_paths():
        assert f"`{path}`" in text
    assert "dummyindex context upgrade" in text
    assert "__LINGUIST_GENERATED__" not in text
