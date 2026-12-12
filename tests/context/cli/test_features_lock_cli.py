"""Lock-taking `features` CLI handlers report a busy lock in one line, exit 1.

The domain raises `TimeoutError` (cli/reconcile.py handles it the same way); a
traceback is not an answer for "another writer holds the lock".
"""

from __future__ import annotations

import functools
import json
from collections.abc import Callable
from pathlib import Path

import pytest

from dummyindex.context.cli import features
from dummyindex.context.domains.features import ops, placement
from dummyindex.context.shared.atomic_io import context_write_lock


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "a.py").write_text("x = 1\n", encoding="utf-8")
    for fid in ("one", "two"):
        d = tmp_path / ".context" / "features" / fid
        d.mkdir(parents=True)
        (d / "feature.json").write_text(
            json.dumps(
                {
                    "feature_id": fid,
                    "kind": "community",
                    "name": fid,
                    "members": [],
                    "files": ["app/a.py", "app/c.py"] if fid == "one" else ["app/b.py"],
                    "entry_points": [],
                    "flow_ids": [],
                }
            ),
            encoding="utf-8",
        )
        (d / "spec.md").write_text("# x\n", encoding="utf-8")
    return tmp_path


def _cases(root: Path) -> dict[str, tuple[Callable[[list[str]], int], list[str]]]:
    r = ["--root", str(root)]
    src = root / "plan-src.md"
    src.write_text("# plan\n", encoding="utf-8")
    return {
        "rename": (features.run_rename, [*r, "--from", "one", "--to", "uno"]),
        "merge": (features.run_merge, [*r, "--from", "one", "--into", "two"]),
        "flow-remove": (
            features.run_flow_remove,
            [*r, "--feature", "one", "--flow", "flow-001"],
        ),
        "scaffold": (
            features.run_scaffold,
            [*r, "--id", "three", "--name", "Three", "--file", "app/a.py"],
        ),
        "assign": (
            features.run_assign_files,
            [*r, "--feature", "two", "--file", "app/a.py"],
        ),
        "unassign": (
            features.run_unassign_files,
            [*r, "--feature", "one", "--file", "app/a.py"],
        ),
        "remove": (features.run_remove, [*r, "--feature", "two", "--force"]),
        "section-write": (
            features.run_section_write,
            [*r, "--feature", "one", "--section", "plan", "--from-file", str(src)],
        ),
        "mark-enriched": (features.run_mark_enriched, [*r, "--feature", "one"]),
    }


@pytest.mark.unit
@pytest.mark.parametrize(
    "name",
    [
        "rename",
        "merge",
        "flow-remove",
        "scaffold",
        "assign",
        "unassign",
        "remove",
        "section-write",
        "mark-enriched",
    ],
)
def test_busy_lock_is_one_line_exit_1(
    name: str,
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    short = functools.partial(context_write_lock, timeout=0.2)
    monkeypatch.setattr(ops, "context_write_lock", short)
    monkeypatch.setattr(placement, "context_write_lock", short)
    handler, args = _cases(root)[name]

    with context_write_lock(root / ".context"):
        rc = handler(args)

    err = capsys.readouterr().err
    assert rc == 1
    assert err.startswith("error: ")
    assert "held by another dummyindex writer" in err
    assert err.count("\n") == 1
