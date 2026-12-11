"""Shard boundaries follow content, so a small edit rewrites few shards.

Greedy size packing shifts every later boundary when one record changes size, so
each rebuild committed megabytes of near-identical shard blobs.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.export import storage
from dummyindex.context.export.storage import read_graph_payload, write_graph_payload

pytestmark = pytest.mark.unit

_CAP = 100_000
_TARGET = 4000


@pytest.fixture
def _small_target(monkeypatch: pytest.MonkeyPatch) -> None:
    # A real target is 64 KiB; shrink it so a small payload spans many shards.
    monkeypatch.setattr(storage, "_CDC_TARGET_BYTES", _TARGET)


def _payload(count: int = 4000) -> dict:
    nodes = [
        {"id": f"n{i:04d}", "label": f"symbol number {i} " + "x" * (i % 17)}
        for i in range(count)
    ]
    links = [
        {"source": f"n{i:04d}", "target": f"n{(i + 1) % count:04d}", "relation": "calls"}
        for i in range(count)
    ]
    return {"directed": False, "multigraph": False, "graph": {}, "nodes": nodes, "links": links}


def _shard_hashes(path: Path) -> set[str]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    return {d["sha256"] for d in manifest["shards"]}


def test_one_changed_record_rewrites_at_most_two_shards(tmp_path: Path, _small_target: None) -> None:
    path = tmp_path / "symbol-graph.json"
    payload = _payload()
    write_graph_payload(payload, path, max_file_bytes=_CAP)
    before = _shard_hashes(path)

    payload["nodes"][20]["label"] += " now much longer " * 4  # size change shifts bytes
    write_graph_payload(payload, path, max_file_bytes=_CAP)
    after = _shard_hashes(path)

    assert len(after - before) <= 2


def test_cuts_follow_target_not_cap(tmp_path: Path, _small_target: None) -> None:
    path = tmp_path / "symbol-graph.json"
    write_graph_payload(_payload(), path, max_file_bytes=_CAP)
    assert len(_shard_hashes(path)) >= 50


def test_inserted_record_does_not_shift_later_shards(tmp_path: Path, _small_target: None) -> None:
    path = tmp_path / "symbol-graph.json"
    payload = _payload()
    write_graph_payload(payload, path, max_file_bytes=_CAP)
    before = _shard_hashes(path)

    payload["nodes"].append({"id": "n0000a", "label": "inserted early in sort order"})
    write_graph_payload(payload, path, max_file_bytes=_CAP)

    assert len(_shard_hashes(path) - before) <= 3


def test_cdc_shards_stay_under_cap_and_round_trip(tmp_path: Path, _small_target: None) -> None:
    path = tmp_path / "symbol-graph.json"
    payload = _payload()
    write_graph_payload(payload, path, max_file_bytes=_CAP)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    for shard in manifest["shards"]:
        assert (tmp_path / shard["path"]).stat().st_size <= _CAP
    got = read_graph_payload(path)
    assert [n["id"] for n in got["nodes"]] == sorted(n["id"] for n in payload["nodes"])
    assert len(got["links"]) == len(payload["links"])


def test_small_cap_keeps_greedy_packing(tmp_path: Path) -> None:
    # Real target (64 KiB) vs a 4 KiB cap: the manifest could overflow its own cap, so stay greedy.
    path = tmp_path / "symbol-graph.json"
    write_graph_payload(_payload(60), path, max_file_bytes=4096)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    sizes = [d["bytes"] for d in manifest["shards"] if d["kind"] == "nodes"]
    assert all(size > 4096 - 300 for size in sizes[:-1])
