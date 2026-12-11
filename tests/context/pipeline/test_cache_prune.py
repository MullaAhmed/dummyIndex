"""Extraction-cache pruning by recency and size.

Entries are named by content hash, so "source file gone" cannot be read from a
name. Recency is the signal: a hit refreshes the entry, and a build prunes what no
run touched for a long time, after its own hits refreshed their entries.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from dummyindex.context.pipeline.io import load_cached, save_cached
from dummyindex.context.pipeline.io.cache import (
    build_read_cache,
    cache_dir,
    file_hash,
    prune_cache,
    set_trusted_cache_dir,
)

pytestmark = pytest.mark.unit

_DAY = 86_400


@pytest.fixture(autouse=True)
def _clear_trusted_override() -> None:
    set_trusted_cache_dir(None)
    yield
    set_trusted_cache_dir(None)


def _entry(cache: Path, name: str, *, age_days: float = 0, size: int = 10) -> Path:
    path = cache / f"{name * 64}.json"
    path.write_bytes(b"x" * size)
    stamp = time.time() - age_days * _DAY
    os.utime(path, (stamp, stamp))
    return path


def _source(root: Path, name: str, text: str) -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path


def _saved_entry(root: Path, source: Path) -> Path:
    save_cached(source, {"nodes": [], "edges": []}, root)
    return cache_dir(root) / f"{file_hash(source, root)}.json"


def test_prune_drops_stale_entries_keeps_fresh(tmp_path: Path) -> None:
    stale = _entry(tmp_path, "a", age_days=90)
    fresh = _entry(tmp_path, "b", age_days=1)
    assert prune_cache(tmp_path, max_age_days=30) == 1
    assert not stale.exists() and fresh.exists()


def test_prune_ignores_foreign_names_and_non_files(tmp_path: Path) -> None:
    foreign = [
        tmp_path / "extraction-version",
        tmp_path / "manifest.json",
        tmp_path / f".{'a' * 64}.json.keep",
    ]
    for path in foreign:
        path.write_text("keep", encoding="utf-8")
        os.utime(path, (1, 1))
    directory = tmp_path / f"{'c' * 64}.json"
    directory.mkdir()
    os.utime(directory, (1, 1))
    assert prune_cache(tmp_path, max_age_days=1) == 0
    assert all(path.exists() for path in [*foreign, directory])


def test_prune_evicts_oldest_first_past_the_byte_cap(tmp_path: Path) -> None:
    oldest = _entry(tmp_path, "a", age_days=3, size=100)
    middle = _entry(tmp_path, "b", age_days=2, size=100)
    newest = _entry(tmp_path, "c", age_days=1, size=100)
    assert prune_cache(tmp_path, max_age_days=30, max_bytes=200) == 1
    assert not oldest.exists() and middle.exists() and newest.exists()


def test_prune_missing_dir_is_a_noop(tmp_path: Path) -> None:
    missing = tmp_path / "nope"
    assert prune_cache(missing) == 0
    assert not missing.exists()


def test_cache_hit_refreshes_entry_age(tmp_path: Path) -> None:
    source = _source(tmp_path, "a.py", "x = 1\n")
    entry = _saved_entry(tmp_path, source)
    old = time.time() - 50 * _DAY
    os.utime(entry, (old, old))
    assert load_cached(source, tmp_path) is not None
    assert entry.stat().st_mtime > time.time() - _DAY


def test_build_prunes_stale_entries_but_keeps_ones_it_hit(tmp_path: Path) -> None:
    hit_source = _source(tmp_path, "hit.py", "x = 1\n")
    hit_entry = _saved_entry(tmp_path, hit_source)
    old = time.time() - 90 * _DAY
    os.utime(hit_entry, (old, old))
    orphan = _entry(cache_dir(tmp_path), "d", age_days=90)

    with build_read_cache():
        assert load_cached(hit_source, tmp_path) is not None
        assert orphan.exists(), "prune must wait for the end of the build"

    assert hit_entry.exists(), "an old entry this build hit must survive"
    assert not orphan.exists()


def test_save_cached_does_not_share_a_fixed_tmp_name(tmp_path: Path) -> None:
    source = _source(tmp_path, "a.py", "x = 1\n")
    entry = cache_dir(tmp_path) / f"{file_hash(source, tmp_path)}.json"
    other_writer = entry.with_suffix(".tmp")
    other_writer.write_text("another writer's bytes", encoding="utf-8")
    save_cached(source, {"nodes": [], "edges": []}, tmp_path)
    assert other_writer.read_text(encoding="utf-8") == "another writer's bytes"
    assert load_cached(source, tmp_path) == {"nodes": [], "edges": []}


# --- fix round: best-effort save, spare this build, orphan tmp files


@pytest.mark.parametrize(
    "error",
    [PermissionError(5, "Access is denied"), OSError(28, "No space left on device")],
    ids=["locked", "disk-full"],
)
def test_save_cached_is_best_effort_when_the_write_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: OSError
) -> None:
    source = _source(tmp_path, "a.py", "x = 1\n")

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise error

    monkeypatch.setattr(os, "replace", refuse)
    assert save_cached(source, {"nodes": [], "edges": []}, tmp_path) is None
    assert list(cache_dir(tmp_path).iterdir()) == [], "no entry and no tmp left behind"


def test_build_over_the_byte_cap_keeps_entries_it_wrote_or_hit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dummyindex.context.pipeline.io import cache

    monkeypatch.setattr(cache, "_MAX_TOTAL_BYTES", 10)  # far below one build's entries
    hit_source = _source(tmp_path, "hit.py", "x = 1\n")
    hit_entry = _saved_entry(tmp_path, hit_source)
    earlier = time.time() - _DAY
    os.utime(hit_entry, (earlier, earlier))
    prior = _entry(cache_dir(tmp_path), "e", age_days=2, size=100)

    with build_read_cache():
        assert load_cached(hit_source, tmp_path) is not None
        written = _saved_entry(tmp_path, _source(tmp_path, "new.py", "y = 2\n"))

    assert hit_entry.exists() and written.exists(), "no thrash inside one build"
    assert not prior.exists(), "older entries still go first"


def test_build_spares_an_entry_stamped_one_clock_tick_before_its_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Linux before 6.13 stamps a file up to one tick behind ``time.time()``."""
    from dummyindex.context.pipeline.io import cache

    monkeypatch.setattr(cache, "_MAX_TOTAL_BYTES", 10)
    with build_read_cache():
        written = _saved_entry(tmp_path, _source(tmp_path, "new.py", "y = 2\n"))
        lagged = cache._BUILD_STARTED_AT - 0.01  # one 10 ms tick
        os.utime(written, (lagged, lagged))

    assert written.exists(), "a coarse file clock must not evict this build's entry"


def test_prune_spare_after_protects_recent_entries_from_age_and_cap(
    tmp_path: Path,
) -> None:
    old = _entry(tmp_path, "a", age_days=90, size=100)
    recent = _entry(tmp_path, "b", age_days=0, size=100)
    assert (
        prune_cache(
            tmp_path, max_age_days=30, max_bytes=10, spare_after=time.time() - 60
        )
        == 1
    )
    assert not old.exists() and recent.exists()


def _orphan(cache: Path, name: str, *, age_days: float) -> Path:
    path = cache / name
    path.write_bytes(b"partial")
    stamp = time.time() - age_days * _DAY
    os.utime(path, (stamp, stamp))
    return path


def test_prune_removes_orphan_tmp_files_older_than_a_day(tmp_path: Path) -> None:
    stale = _orphan(tmp_path, f".{'a' * 64}.json.k3j2x9.tmp", age_days=2)
    stamp = _orphan(tmp_path, ".extraction-version.q1w2e3.tmp", age_days=5)
    live_writer = _orphan(tmp_path, f".{'b' * 64}.json.zzzzzz.tmp", age_days=0)
    fresh_entry = _entry(tmp_path, "c", age_days=1)
    assert prune_cache(tmp_path) == 2
    assert not stale.exists() and not stamp.exists()
    assert live_writer.exists() and fresh_entry.exists()


def test_prune_tmp_sweep_leaves_foreign_and_linked_names(tmp_path: Path) -> None:
    keep = [
        _orphan(tmp_path, "notes.tmp", age_days=9),  # not a dotted atomic-write tmp
        _orphan(tmp_path, ".keep.json", age_days=9),
        _orphan(tmp_path, "manifest.json", age_days=9),
    ]
    directory = tmp_path / ".dir.tmp"
    directory.mkdir()
    os.utime(directory, (1, 1))
    assert prune_cache(tmp_path) == 0
    assert all(path.exists() for path in [*keep, directory])
