"""Tests for the .context write lock and the fixed-suffix tmp regression guard."""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import pytest

from dummyindex.context.domains.features import helpers
from dummyindex.context.shared.atomic_io import context_write_lock

SRC = Path(__file__).resolve().parents[3] / "dummyindex" / "context"
TMP_PATTERN_FILES = [
    "domains/features/helpers.py",
    "build/meta.py",
    "build/manifest.py",
    "build/conventions.py",
    "build/maps.py",
    "build/tree.py",
    "claude_settings.py",
]


def _lock_path(context_dir: Path) -> Path:
    return context_dir / "cache" / ".write.lock"


@pytest.mark.unit
def test_lock_is_exclusive(tmp_path: Path) -> None:
    with context_write_lock(tmp_path):
        with pytest.raises(TimeoutError, match="held by another dummyindex writer"):
            with context_write_lock(tmp_path, timeout=0.2):
                pass


@pytest.mark.unit
def test_stale_lock_is_broken(tmp_path: Path) -> None:
    lock = _lock_path(tmp_path)
    lock.parent.mkdir(parents=True)
    lock.write_text("999999", encoding="utf-8")
    old = time.time() - 3600
    os.utime(lock, (old, old))

    with context_write_lock(tmp_path, timeout=1.0, stale_after=1):
        assert lock.exists()


@pytest.mark.unit
def test_lock_released_after_exception(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError):
        with context_write_lock(tmp_path):
            raise RuntimeError("boom")

    assert not _lock_path(tmp_path).exists()
    with context_write_lock(tmp_path, timeout=0.2):
        pass


@pytest.mark.unit
@pytest.mark.parametrize("rel", TMP_PATTERN_FILES)
def test_no_fixed_suffix_tmp_writes(rel: str) -> None:
    text = (SRC / rel).read_text(encoding="utf-8")
    assert '+ ".tmp"' not in text


@pytest.mark.unit
def test_concurrent_write_json_never_loses_or_leaks(tmp_path: Path) -> None:
    target = tmp_path / "shared.json"
    errors: list[BaseException] = []

    def writer(index: int) -> None:
        try:
            for step in range(50):
                helpers._write_json(target, {"writer": index, "step": step})
        except BaseException as exc:  # noqa: BLE001 - surface any thread failure
            errors.append(exc)

    threads = [threading.Thread(target=writer, args=(i,)) for i in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    assert list(tmp_path.glob("*.tmp")) == []
    assert target.exists()


def _denied_open(monkeypatch: pytest.MonkeyPatch, os_name: str, failures: int) -> list:
    """Make the first ``failures`` calls of ``os.open`` raise PermissionError."""
    real_open = os.open
    calls: list[object] = []

    def fake_open(path, flags, *args, **kwargs):  # type: ignore[no-untyped-def]
        calls.append(path)
        if len(calls) <= failures:
            raise PermissionError(13, "lock being removed")
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "name", os_name)
    monkeypatch.setattr(os, "open", fake_open)
    return calls


@pytest.mark.unit
def test_lock_retries_windows_permission_error_then_acquires(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _denied_open(monkeypatch, "nt", failures=2)

    with context_write_lock(tmp_path, timeout=5.0):
        assert _lock_path(tmp_path).is_file()

    assert len(calls) == 3


@pytest.mark.unit
def test_lock_persistent_windows_permission_error_times_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _denied_open(monkeypatch, "nt", failures=10_000)

    with pytest.raises(TimeoutError, match="cannot create"):
        with context_write_lock(tmp_path, timeout=0.2):
            pass

    assert len(calls) > 1


@pytest.mark.unit
def test_lock_permission_error_is_raised_directly_off_windows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _denied_open(monkeypatch, "posix", failures=10_000)

    with pytest.raises(PermissionError):
        with context_write_lock(tmp_path, timeout=0.2):
            pass

    assert len(calls) == 1
