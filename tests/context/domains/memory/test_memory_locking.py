"""Tier-store read-modify-write runs under ``context_write_lock``."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

import pytest

from dummyindex.context.domains.memory import breadcrumb, nudge, roll
from dummyindex.context.domains.memory.models import BreadcrumbFacts
from dummyindex.context.domains.memory.store import ensure_memory_store, memory_dir

_FACTS = BreadcrumbFacts(
    branch="main",
    files_changed=0,
    insertions=0,
    deletions=0,
    changed_files=(),
    main_turns=1,
    subagents=0,
)


def _spy(monkeypatch: pytest.MonkeyPatch, module, *names: str) -> list[str]:
    """Record the lock and each wrapped call, in order, on one event list."""
    events: list[str] = []

    @contextmanager
    def lock(context_dir: Path, **kwargs: float):
        events.append(
            "lock" if "timeout" not in kwargs else f"lock:{kwargs['timeout']}"
        )
        yield
        events.append("unlock")

    monkeypatch.setattr(module, "context_write_lock", lock)
    for name in names:
        real = getattr(module, name)

        def wrapped(*args, _real=real, _name=name, **kwargs):
            events.append(_name)
            return _real(*args, **kwargs)

        monkeypatch.setattr(module, name, wrapped)
    return events


@pytest.mark.unit
def test_breadcrumb_read_and_write_hold_the_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = tmp_path / ".context"
    ensure_memory_store(ctx)
    events = _spy(monkeypatch, breadcrumb, "read_text_or_empty", "write_text_atomic")

    breadcrumb.write_breadcrumb(ctx, _FACTS, datetime(2026, 6, 8, 14, 5))

    assert events == [
        "lock:5.0",
        "read_text_or_empty",
        "write_text_atomic",
        "unlock",
    ]


@pytest.mark.unit
def test_nudge_state_read_and_write_hold_the_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = tmp_path / ".context"
    events = _spy(monkeypatch, nudge, "_load_state", "write_text_atomic")

    nudge.mark_nudged(ctx, "sess-1", datetime(2026, 6, 8, 14, 5))

    assert events == ["lock:5.0", "_load_state", "write_text_atomic", "unlock"]


@pytest.mark.unit
def test_roll_read_and_write_hold_the_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = tmp_path / ".context"
    ensure_memory_store(ctx)
    now_md = memory_dir(ctx) / "now.md"
    now_md.write_text("# Now\n\n## 2026-06-01 | old\nbody\n", encoding="utf-8")
    events = _spy(monkeypatch, roll, "read_text_or_empty", "write_text_atomic")

    roll.roll_tiers(ctx, today=date(2026, 6, 5))

    assert events[0] == "lock" and events[-1] == "unlock"
    assert events.count("read_text_or_empty") == 3
    assert "write_text_atomic" in events


@pytest.mark.unit
def test_breadcrumb_hook_fails_open_when_the_lock_is_held(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def busy(*_args, **_kwargs):
        raise TimeoutError("held by another dummyindex writer")

    monkeypatch.setattr(breadcrumb, "remember_plugin_present", lambda _root: False)
    monkeypatch.setattr(breadcrumb, "write_breadcrumb", busy)

    assert (
        breadcrumb.run_breadcrumb(
            root=tmp_path, main_transcript=None, now=datetime(2026, 6, 8)
        )
        is False
    )
