"""`check --budget --update-ratchet` words a refused seed by what happened.

An unrecorded doc over the ceiling is not seeded; it used to print
`grew None -> N`, which names a recorded size that does not exist.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dummyindex.context.cli import check

DOC = ".context/PROJECT.md"


def _write(root: Path, rel: str, words: int) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(" ".join(["w"] * words), encoding="utf-8")


@pytest.mark.unit
def test_unrecorded_doc_over_ceiling_says_not_seeded(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, DOC, 5000)

    rc = check.run(["--budget", "--update-ratchet", "--root", str(tmp_path)])

    out = capsys.readouterr().out
    assert rc == 1
    assert f"refused: {DOC} has 5000 words, over the ceiling; not seeded" in out
    assert "None" not in out


@pytest.mark.unit
def test_recorded_doc_that_grew_keeps_the_grew_wording(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, DOC, 20)
    ratchet = tmp_path / ".context/doc-budget.txt"
    ratchet.write_text(f"{DOC}\t10\n", encoding="utf-8")

    rc = check.run(["--budget", "--update-ratchet", "--root", str(tmp_path)])

    assert rc == 1
    assert f"refused: {DOC} grew 10 -> 20 words" in capsys.readouterr().out
