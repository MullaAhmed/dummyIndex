"""Committed ack store: ``.context/drift-acks.json`` with a legacy cache read."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.domains.drift_acks import (
    LEGACY_ACKS_REL,
    append_ack,
    clear_acks,
    drop_feature_acks,
    read_acks,
)


def _legacy(context_dir: Path, entries: list[dict]) -> None:
    path = context_dir / LEGACY_ACKS_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"schema_version": 1, "acks": entries}), encoding="utf-8"
    )


@pytest.mark.unit
def test_append_writes_committed_file_not_cache(tmp_path: Path) -> None:
    context_dir = tmp_path / ".context"
    append_ack(context_dir, feature_id="auth", acked_sha="a1")
    assert (context_dir / "drift-acks.json").is_file()
    assert not (context_dir / "cache" / "drift-acks.json").exists()


@pytest.mark.unit
def test_legacy_only_store_is_read(tmp_path: Path) -> None:
    context_dir = tmp_path / ".context"
    _legacy(context_dir, [{"feature_id": "auth", "acked_sha": "old"}])
    acks = read_acks(context_dir)
    assert [a["acked_sha"] for a in acks] == ["old"]


@pytest.mark.unit
def test_first_write_moves_legacy_entries_into_new_file(tmp_path: Path) -> None:
    context_dir = tmp_path / ".context"
    _legacy(context_dir, [{"feature_id": "auth", "acked_sha": "old"}])
    append_ack(context_dir, feature_id="db", acked_sha="new")
    new = json.loads((context_dir / "drift-acks.json").read_text(encoding="utf-8"))
    assert [a["acked_sha"] for a in new["acks"]] == ["old", "new"]


@pytest.mark.unit
def test_clear_counts_legacy_entries(tmp_path: Path) -> None:
    context_dir = tmp_path / ".context"
    _legacy(context_dir, [{"feature_id": "auth", "acked_sha": "old"}])
    assert clear_acks(context_dir) == 1
    assert read_acks(context_dir) == []


@pytest.mark.unit
def test_drop_feature_acks_removes_only_named_feature(tmp_path: Path) -> None:
    context_dir = tmp_path / ".context"
    append_ack(context_dir, feature_id="auth", acked_sha="a1")
    append_ack(context_dir, feature_id="db", acked_sha="d1")
    assert drop_feature_acks(context_dir, "auth") == 1
    assert [a["feature_id"] for a in read_acks(context_dir)] == ["db"]


@pytest.mark.unit
def test_drop_feature_acks_no_match_does_not_write(tmp_path: Path) -> None:
    context_dir = tmp_path / ".context"
    append_ack(context_dir, feature_id="db", acked_sha="d1")
    target = context_dir / "drift-acks.json"
    before = target.stat().st_mtime_ns
    assert drop_feature_acks(context_dir, "auth") == 0
    assert target.stat().st_mtime_ns == before
