"""Tests for dummyindex.context.bootstrap — CLAUDE.md managed-block writer."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from dummyindex.context.output.bootstrap import (
    ALWAYS_ON_OUTPUT_POLICY,
    ALWAYS_ON_SKILL_POLICY,
    BEGIN_MARKER,
    END_MARKER,
    UnbalancedMarkersError,
    bootstrap_claude_md,
    generate_managed_block,
)


def _wrote_block(content: str) -> bool:
    return BEGIN_MARKER in content and END_MARKER in content


def _block_span(content: str) -> tuple[int, int]:
    begin = content.index(BEGIN_MARKER)
    end = content.index(END_MARKER) + len(END_MARKER)
    return begin, end


@pytest.mark.unit
def test_creates_file_when_missing(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    assert not claude_md.exists()
    result = bootstrap_claude_md(claude_md)
    assert claude_md.exists()
    assert result == claude_md.read_text(encoding="utf-8")
    assert _wrote_block(result)
    assert result.endswith("\n")


@pytest.mark.unit
@pytest.mark.usefixtures("posix_file_modes")
def test_new_file_mode_respects_process_umask(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    previous_umask = os.umask(0o027)
    try:
        bootstrap_claude_md(claude_md)
    finally:
        os.umask(previous_umask)

    assert claude_md.stat().st_mode & 0o777 == 0o640


@pytest.mark.unit
def test_appends_to_existing_without_block(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text("# My project\n\nExisting content here.\n", encoding="utf-8")
    bootstrap_claude_md(claude_md)
    final = claude_md.read_text(encoding="utf-8")
    assert "# My project" in final
    assert "Existing content here." in final
    assert _wrote_block(final)
    # Block should come AFTER existing content
    assert final.index("# My project") < final.index(BEGIN_MARKER)


@pytest.mark.unit
def test_replaces_existing_block_in_place(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    initial = bootstrap_claude_md(claude_md)
    assert _wrote_block(initial)
    second = bootstrap_claude_md(claude_md)
    assert second == initial  # idempotent


@pytest.mark.unit
def test_replaces_block_when_content_changes(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    bootstrap_claude_md(claude_md, block_body="# OLD")
    bootstrap_claude_md(claude_md, block_body="# NEW")
    final = claude_md.read_text(encoding="utf-8")
    assert "# NEW" in final
    assert "# OLD" not in final
    assert final.count(BEGIN_MARKER) == 1
    assert final.count(END_MARKER) == 1


@pytest.mark.unit
def test_block_in_middle_preserves_surrounding_content(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    block = f"{BEGIN_MARKER}\nOLD BODY\n{END_MARKER}"
    claude_md.write_text(
        f"# Heading\n\nBefore block.\n\n{block}\n\nAfter block.\n",
        encoding="utf-8",
    )
    bootstrap_claude_md(claude_md, block_body="NEW BODY")
    final = claude_md.read_text(encoding="utf-8")
    assert "Before block." in final
    assert "After block." in final
    assert "NEW BODY" in final
    assert "OLD BODY" not in final
    assert final.count(BEGIN_MARKER) == 1


@pytest.mark.unit
def test_raises_on_unbalanced_begin_without_end(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text(
        f"# Project\n\n{BEGIN_MARKER}\nNo end here.\n", encoding="utf-8"
    )
    with pytest.raises(UnbalancedMarkersError, match="begin marker"):
        bootstrap_claude_md(claude_md)


@pytest.mark.unit
def test_raises_on_end_without_begin(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text(f"# Project\n\n{END_MARKER}\nNo begin.\n", encoding="utf-8")
    with pytest.raises(UnbalancedMarkersError, match="end marker"):
        bootstrap_claude_md(claude_md)


@pytest.mark.unit
def test_raises_on_duplicate_blocks(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    block = f"{BEGIN_MARKER}\nbody\n{END_MARKER}"
    claude_md.write_text(f"{block}\n\nsome content\n\n{block}\n", encoding="utf-8")
    with pytest.raises(UnbalancedMarkersError, match="dummyindex managed blocks"):
        bootstrap_claude_md(claude_md)


@pytest.mark.unit
def test_inline_quoted_markers_are_not_control_syntax(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    original = (
        "# Troubleshooting\n\n"
        f"A log may quote `{BEGIN_MARKER}` and `{END_MARKER}` inline.\n"
    )
    claude_md.write_text(original, encoding="utf-8")

    bootstrap_claude_md(claude_md)

    final = claude_md.read_text(encoding="utf-8")
    assert final.startswith(original)
    assert final.splitlines().count(BEGIN_MARKER) == 1
    assert final.splitlines().count(END_MARKER) == 1


@pytest.mark.unit
def test_reversed_standalone_markers_fail_without_modifying_file(
    tmp_path: Path,
) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    original = f"# Project\n\n{END_MARKER}\nbody\n{BEGIN_MARKER}\n"
    claude_md.write_text(original, encoding="utf-8")

    with pytest.raises(UnbalancedMarkersError, match="end marker before"):
        bootstrap_claude_md(claude_md)

    assert claude_md.read_text(encoding="utf-8") == original
    assert not (tmp_path / "CLAUDE.md.tmp").exists()


@pytest.mark.unit
def test_atomic_write_no_tmp_remains(tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    bootstrap_claude_md(claude_md)
    assert not list(tmp_path.glob("CLAUDE.md.tmp"))
    assert not list(tmp_path.glob(".CLAUDE.md.*.tmp"))


@pytest.mark.unit
def test_atomic_write_does_not_clobber_fixed_adjacent_tmp_name(
    tmp_path: Path,
) -> None:
    fixed_tmp = tmp_path / "CLAUDE.md.tmp"
    fixed_tmp.write_text("user-owned temp\n", encoding="utf-8")

    bootstrap_claude_md(tmp_path / "CLAUDE.md")

    assert fixed_tmp.read_text(encoding="utf-8") == "user-owned temp\n"
    assert not list(tmp_path.glob(".CLAUDE.md.*.tmp"))


@pytest.mark.unit
@pytest.mark.usefixtures("real_symlinks")
def test_update_preserves_symlink_and_target_mode(tmp_path: Path) -> None:
    target = tmp_path / "shared-guidance.md"
    target.write_text("# Shared rules\n", encoding="utf-8")
    target.chmod(0o640)
    original_mode = target.stat().st_mode
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.symlink_to(target.name)

    bootstrap_claude_md(claude_md)

    assert claude_md.is_symlink()
    assert "# Shared rules" in target.read_text(encoding="utf-8")
    assert _wrote_block(target.read_text(encoding="utf-8"))
    assert target.stat().st_mode == original_mode


@pytest.mark.unit
def test_generated_block_is_short_pointer() -> None:
    """The managed block is a 3-line pointer at .context/HOW_TO_USE.md.
    Detailed navigation lives in HOW_TO_USE.md, not duplicated here."""
    body = generate_managed_block()
    assert ".context/HOW_TO_USE.md" in body
    assert "dummyindex context rebuild --changed" in body
    assert body.count(ALWAYS_ON_OUTPUT_POLICY) == 1
    assert body.count(ALWAYS_ON_SKILL_POLICY) == 1
    # Must stay small — duplicating navigation rules in CLAUDE.md was the bug
    # the shrink fixed. The STE policy is split into short paragraphs (style
    # lint), which adds blank lines, so the ceiling allows for them.
    assert len(body.splitlines()) <= 20, (
        f"managed block is {len(body.splitlines())} lines; should stay terse"
    )


@pytest.mark.unit
@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_default_policy_refresh_preserves_user_content_and_markers(
    tmp_path: Path,
    newline: str,
) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    original = (
        "# Team rules\n\nBefore.\n\n"
        f"{BEGIN_MARKER}\nOLD MANAGED BODY\n{END_MARKER}\n\n"
        "After.\n"
    ).replace("\n", newline)
    claude_md.write_bytes(original.encode("utf-8"))

    first = bootstrap_claude_md(claude_md)
    second = bootstrap_claude_md(claude_md)

    assert first == second
    assert first.startswith("# Team rules\n\nBefore.\n\n".replace("\n", newline))
    assert first.endswith("\n\nAfter.\n".replace("\n", newline))
    assert "OLD MANAGED BODY" not in first
    body = first.replace("\r\n", "\n")
    assert body.count(ALWAYS_ON_OUTPUT_POLICY) == 1
    assert body.count(ALWAYS_ON_SKILL_POLICY) == 1
    assert first.count(BEGIN_MARKER) == 1
    assert first.count(END_MARKER) == 1


@pytest.mark.unit
def test_create_in_nonexistent_parent_dir(tmp_path: Path) -> None:
    nested = tmp_path / "fresh" / "repo" / "CLAUDE.md"
    bootstrap_claude_md(nested)
    assert nested.exists()
    assert _wrote_block(nested.read_text(encoding="utf-8"))


@pytest.mark.unit
def test_repo_docs_follow_ste_not_caveman_in_policy_and_reminder() -> None:
    from dummyindex.context.output.bootstrap import (
        ALWAYS_ON_TURN_REMINDER,
        STE_DOC_STANDARD,
    )

    assert "ASD-STE100" in ALWAYS_ON_OUTPUT_POLICY
    assert STE_DOC_STANDARD in ALWAYS_ON_OUTPUT_POLICY
    assert "caveman style" not in ALWAYS_ON_OUTPUT_POLICY
    assert "Repo docs follow ASD-STE100" in ALWAYS_ON_TURN_REMINDER
    assert "caveman style" not in ALWAYS_ON_TURN_REMINDER
