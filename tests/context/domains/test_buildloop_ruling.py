"""A GATE ruling is recorded under the checklist lock, beside the tick record."""

from __future__ import annotations

from pathlib import Path

import pytest


def _checklist(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "checklist.md"
    path.write_text("- [ ] Add parser <!-- check: echo ok -->\n", encoding="utf-8")
    return path


@pytest.mark.unit
def test_gate_ruling_is_recorded_under_the_checklist_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from contextlib import contextmanager

    from dummyindex.context.domains.buildloop import receipts

    path = _checklist(tmp_path / ".context" / "proposals" / "work")
    events: list[str] = []

    @contextmanager
    def lock(checklist: Path):
        events.append("lock")
        yield
        events.append("unlock")

    real_write = receipts.write_text_atomic

    def write(target: Path, text: str) -> None:
        events.append("write")
        real_write(target, text)

    monkeypatch.setattr(receipts, "_mutation_lock", lock)
    monkeypatch.setattr(receipts, "write_text_atomic", write)

    receipts.record_ruling(path, "gate-x", "use the v2 schema")

    assert events == ["lock", "write", "unlock"]
    stored = (path.parent / "checks.json").read_text(encoding="utf-8")
    assert '"gate_ruling": "use the v2 schema"' in stored


@pytest.mark.unit
def test_gate_ruling_keeps_an_existing_tick_record(tmp_path: Path) -> None:
    import json

    from dummyindex.context.domains.buildloop.receipts import record_ruling

    path = _checklist(tmp_path / ".context" / "proposals" / "work")
    checks = path.parent / "checks.json"
    checks.write_text(json.dumps({"gate-x": {"task_id": "gate-x", "state": "ok"}}))

    record_ruling(path, "gate-x", "ship it")

    assert json.loads(checks.read_text(encoding="utf-8"))["gate-x"] == {
        "task_id": "gate-x",
        "state": "ok",
        "gate_ruling": "ship it",
    }
