"""``council.append_log`` is locked, atomic and never resets a corrupt log."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import pytest

from dummyindex.context.domains import council
from dummyindex.context.domains.council import CouncilLogError, append_log


def _features(tmp_path: Path) -> Path:
    features = tmp_path / ".context" / "features"
    (features / "alpha").mkdir(parents=True)
    return features


@pytest.mark.unit
def test_corrupt_council_log_is_refused_and_kept(tmp_path: Path) -> None:
    features = _features(tmp_path)
    log = features / "alpha" / "council" / "_council-log.json"
    log.parent.mkdir()
    log.write_text("{torn", encoding="utf-8")

    with pytest.raises(CouncilLogError, match="unreadable"):
        append_log(features, feature_id="alpha", stage=1, agent="a", status="started")

    assert log.read_text(encoding="utf-8") == "{torn"


@pytest.mark.unit
def test_council_log_append_is_locked_and_atomic(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[str] = []

    @contextmanager
    def lock(context_dir: Path):
        events.append(f"lock:{context_dir.name}")
        yield
        events.append("unlock")

    real_write = council.write_text_atomic

    def write(path: Path, text: str) -> None:
        events.append(f"write:{path.name}")
        real_write(path, text)

    monkeypatch.setattr(council, "context_write_lock", lock)
    monkeypatch.setattr(council, "write_text_atomic", write)
    features = _features(tmp_path)

    append_log(features, feature_id="alpha", stage=1, agent="a", status="started")

    assert events == ["lock:.context", "write:_council-log.json", "unlock"]
    assert not list((features / "alpha" / "council").glob("*.tmp"))


@pytest.mark.integration
def test_no_writer_takes_the_non_reentrant_lock_while_holding_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``merge_feature`` logs to the council; both lock, so neither may nest."""
    from dummyindex.context.domains.features import ops, placement
    from tests.context.domains.features.test_features import _two_feature_scaffold

    held: list[str] = []

    @contextmanager
    def guard(context_dir: Path):
        assert not held, "nested context_write_lock would deadlock"
        held.append(context_dir.name)
        try:
            yield
        finally:
            held.pop()

    for module in (council, ops, placement):
        monkeypatch.setattr(module, "context_write_lock", guard)
    features = _two_feature_scaffold(tmp_path)

    ops.merge_feature(
        features, from_id="community-1", into_id="community-0", as_section="supporting"
    )

    log = features / "community-0" / "council" / "_council-log.json"
    assert "architect" in log.read_text(encoding="utf-8")
