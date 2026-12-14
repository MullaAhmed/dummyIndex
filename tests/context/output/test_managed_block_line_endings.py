"""A managed-block write keeps the line ending the file already uses."""

from __future__ import annotations

from pathlib import Path

import pytest

from dummyindex.context.output.agents_md import (
    AGENTS_BEGIN_MARKER,
    AGENTS_END_MARKER,
    bootstrap_project_agents_md,
    refresh_project_agents_md,
)
from dummyindex.context.output.bootstrap import (
    BEGIN_MARKER,
    END_MARKER,
    bootstrap_claude_md,
    refresh_managed_block,
)


@pytest.fixture(autouse=True)
def codex_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    configured = tmp_path / ".test-codex-home"
    configured.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(configured))


def _stale(begin: str, end: str, eol: bytes) -> tuple[bytes, bytes]:
    prefix = eol.join([b"# Mine", b"", b""])
    block = eol.join([begin.encode(), b"old body", end.encode()])
    suffix = eol.join([b"", b"", b"tail", b""])
    return prefix + block + suffix, suffix


def _assert_only_block_changed(
    path: Path, original: bytes, suffix: bytes, begin: str, eol: bytes
) -> None:
    after = path.read_bytes()
    assert after.startswith(original[: original.index(begin.encode())])
    assert after.endswith(suffix)
    assert b"old body" not in after
    if eol == b"\r\n":
        assert after.count(b"\n") == after.count(b"\r\n")
    else:
        assert b"\r" not in after


@pytest.mark.parametrize("eol", [b"\n", b"\r\n"])
def test_claude_refresh_keeps_the_line_ending(tmp_path: Path, eol: bytes) -> None:
    path = tmp_path / "CLAUDE.md"
    original, suffix = _stale(BEGIN_MARKER, END_MARKER, eol)
    path.write_bytes(original)

    assert refresh_managed_block(tmp_path, path)

    _assert_only_block_changed(path, original, suffix, BEGIN_MARKER, eol)
    assert not refresh_managed_block(tmp_path, path)


@pytest.mark.parametrize("eol", [b"\n", b"\r\n"])
def test_agents_refresh_keeps_the_line_ending(tmp_path: Path, eol: bytes) -> None:
    path = tmp_path / "AGENTS.md"
    original, suffix = _stale(AGENTS_BEGIN_MARKER, AGENTS_END_MARKER, eol)
    path.write_bytes(original)

    assert refresh_project_agents_md(tmp_path)

    _assert_only_block_changed(path, original, suffix, AGENTS_BEGIN_MARKER, eol)
    assert not refresh_project_agents_md(tmp_path)


@pytest.mark.parametrize("place_first", [False, True])
def test_new_block_in_crlf_file_has_crlf_separators(
    tmp_path: Path, place_first: bool
) -> None:
    path = tmp_path / "CLAUDE.md"
    path.write_bytes(b"# Mine\r\ntail\r\n")

    bootstrap_claude_md(path, place_first=place_first)

    after = path.read_bytes()
    assert after.count(b"\n") == after.count(b"\r\n")
    assert b"# Mine\r\ntail\r\n" in after


def test_new_files_stay_lf(tmp_path: Path) -> None:
    bootstrap_claude_md(tmp_path / "CLAUDE.md")
    bootstrap_project_agents_md(tmp_path)

    for name in ("CLAUDE.md", "AGENTS.md"):
        assert b"\r" not in (tmp_path / name).read_bytes()
