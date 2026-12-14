"""One project-root rule for every checklist writer: the ``.context`` ancestor."""

from __future__ import annotations

from pathlib import Path

import pytest

from dummyindex.context.domains.buildloop import BuildLoopError, flip_item
from dummyindex.context.domains.buildloop.checklist import checklist_root
from dummyindex.context.domains.buildloop.receipts import check_by_running


def _checklist(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "checklist.md"
    path.write_text("- [ ] Add parser <!-- check: echo ok -->\n", encoding="utf-8")
    return path


@pytest.mark.unit
@pytest.mark.parametrize("depth", ["proposals/work", "scratch", "a/b/c"])
def test_root_is_the_parent_of_the_context_ancestor(tmp_path: Path, depth: str) -> None:
    path = _checklist(tmp_path / ".context" / depth)
    assert checklist_root(path) == tmp_path


@pytest.mark.unit
def test_checklist_outside_a_context_dir_is_an_error(tmp_path: Path) -> None:
    path = _checklist(tmp_path / "loose")
    with pytest.raises(BuildLoopError, match=r"\.context"):
        checklist_root(path)


@pytest.mark.unit
def test_receipt_check_outside_a_context_dir_does_not_run(tmp_path: Path) -> None:
    path = _checklist(tmp_path / "a" / "b" / "c" / "d")
    with pytest.raises(BuildLoopError, match=r"\.context"):
        check_by_running(path, 0)
    assert "- [ ]" in path.read_text(encoding="utf-8")


@pytest.mark.unit
def test_shallow_checklist_path_is_a_typed_error(tmp_path: Path, monkeypatch) -> None:
    path = _checklist(tmp_path)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(BuildLoopError):
        check_by_running(Path(path.name), 0)


@pytest.mark.unit
def test_flip_uses_the_same_root_rule(tmp_path: Path) -> None:
    path = _checklist(tmp_path / "loose")
    with pytest.raises(BuildLoopError, match=r"\.context"):
        flip_item(path, 0)
