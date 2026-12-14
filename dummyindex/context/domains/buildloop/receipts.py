"""Content-bound per-task execution records, separate from checklist marks."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from dummyindex.context.shared.atomic_io import write_text_atomic

from ...build.git_delta import head_commit
from .check_runner import DEFAULT_CHECK_TIMEOUT, CheckRun, run_check
from .checklist import (
    _flip_item_unlocked,
    _mutation_lock,
    _resolve_index,
    checklist_root,
    find_item,
    flip_item,
    parse_checklist,
)
from .errors import BuildLoopError, CheckFailedError
from .models import ChecklistItem, ItemKind


def check_with_receipt(
    path: Path,
    key: str,
    receipt_path: Path,
    *,
    timeout: float = DEFAULT_CHECK_TIMEOUT,
) -> ChecklistItem:
    """Validate task/artifact identity, run the declared check, record, then tick."""
    try:
        if receipt_path.stat().st_size > 1_000_000:
            raise BuildLoopError("task receipt exceeds 1 MB")
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BuildLoopError(f"invalid task receipt: {exc}") from exc
    return _run_and_tick(path, key, receipt, timeout)


def check_by_running(
    path: Path, key: str, *, timeout: float = DEFAULT_CHECK_TIMEOUT
) -> ChecklistItem:
    """Tick without a receipt. A declared check runs first and is recorded."""
    item = find_item(parse_checklist(path), key)
    if item.done or not item.check:
        return flip_item(path, key)
    return _run_and_tick(path, key, None, timeout)


def _run_and_tick(
    path: Path, key: str, receipt: dict | None, timeout: float
) -> ChecklistItem:
    # The run stays outside the lock: it takes minutes, other ticks wait 5 s.
    item = find_item(parse_checklist(path), key)
    must_run = bool(item.check) and not item.done
    if must_run and item.kind is ItemKind.DEFERRED and receipt is not None:
        raise BuildLoopError(
            "item is deferred; only a bare --check ticks it, by running its check"
        )
    root = checklist_root(path)
    if receipt is not None:
        _validate_or_wrap(receipt, item, root)  # fail before a long run
    run = run_check(item.check, root, timeout) if must_run else None

    with _mutation_lock(path):
        items = parse_checklist(path)
        current = items[_resolve_index(items, key)]
        if (current.item_id, current.check, current.kind) != (
            item.item_id,
            item.check,
            item.kind,
        ):
            raise BuildLoopError("item changed while its check ran; rerun --check")
        failed = run is not None and not run.passed
        if receipt is not None and not failed:
            _validate_or_wrap(receipt, current, root)  # the check may edit files
        if not (failed and current.done):
            _store(
                path.parent / "checks.json", current, None if failed else receipt, run
            )
        if failed:
            raise CheckFailedError(_failure_message(run, timeout))
        # Recording an execution does not claim the box was updated if this fails.
        return _flip_item_unlocked(path, key)


def record_ruling(path: Path, item_id: str, ruling: str) -> None:
    """Keep a GATE decision beside the tick record, under the checklist lock.

    ``checks.json`` is keyed by task ID. A parallel wave tick writes the same
    file, so the read-modify-write must hold the lock the tick holds.
    """
    stored_path = path.parent / "checks.json"
    with _mutation_lock(path):
        try:
            stored = (
                json.loads(stored_path.read_text(encoding="utf-8"))
                if stored_path.exists()
                else {}
            )
            record = stored.get(item_id, {"task_id": item_id})
            record["gate_ruling"] = ruling
            stored[item_id] = record
            write_text_atomic(
                stored_path, json.dumps(stored, indent=2, sort_keys=True) + "\n"
            )
        except (AttributeError, OSError, TypeError, ValueError) as exc:
            raise BuildLoopError(f"cannot record the ruling: {exc}") from exc


def _store(
    stored_path: Path,
    item: ChecklistItem,
    receipt: dict | None,
    run: CheckRun | None,
) -> None:
    try:
        stored = (
            json.loads(stored_path.read_text(encoding="utf-8"))
            if stored_path.exists()
            else {}
        )
        record = {**(receipt or {}), "task_id": item.item_id}
        if item.check:
            # Only a measured run speaks for a declared check.
            record.pop("check", None)
            measured = (
                run.record() if run else stored.get(item.item_id, {}).get("check")
            )
            if measured:
                record["check"] = measured
        stored[item.item_id] = record
        write_text_atomic(
            stored_path, json.dumps(stored, indent=2, sort_keys=True) + "\n"
        )
    except (AttributeError, OSError, TypeError, ValueError) as exc:
        raise BuildLoopError(f"cannot record the check: {exc}") from exc


def _failure_message(run: CheckRun, timeout: float) -> str:
    reason = (
        f"timed out after {timeout:g} s"
        if run.exit_code is None
        else f"failed with exit_code {run.exit_code}"
    )
    return f"declared check {reason}: {run.command}\n{run.tail}".rstrip()


def _validate_or_wrap(receipt: dict, item: ChecklistItem, root: Path) -> None:
    try:
        validate_receipt(receipt, item, root)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise BuildLoopError(f"invalid task receipt: {exc}") from exc


def validate_receipt(receipt: dict, item: ChecklistItem, root: Path) -> None:
    if not isinstance(receipt, dict):
        raise BuildLoopError("receipt must be an object")
    if (
        "task_id" in receipt
        and "item_id" in receipt
        and receipt["task_id"] != receipt["item_id"]
    ):
        raise BuildLoopError("conflicting task_id and legacy item_id")
    if receipt.get("task_id", receipt.get("item_id")) != item.item_id:
        raise BuildLoopError("receipt task_id does not identify the selected task")
    expected = hashlib.sha256(item.text.encode("utf-8")).hexdigest()
    if receipt.get("task_sha256", receipt.get("item_sha256")) != expected:
        raise BuildLoopError("task text changed after the receipt was produced")
    if "source_commit" not in receipt or receipt["source_commit"] != head_commit(root):
        raise BuildLoopError("task receipt source_commit is stale")
    state = receipt.get("state")
    if state not in {"implemented", "evaluated", "applied", "verified"}:
        raise BuildLoopError(
            "receipt state must be implemented|evaluated|applied|verified"
        )
    if not receipt.get("artifacts"):
        raise BuildLoopError("task receipt requires scoped artifact identities")
    if state != "implemented" and not receipt.get("evidence"):
        raise BuildLoopError(
            "evaluated/applied/verified task requires outcome evidence"
        )
    _validate_check(receipt, item)
    for row in [*receipt["artifacts"], *receipt.get("evidence", [])]:
        target = (root / row["path"]).resolve()
        if not target.is_relative_to(root.resolve()):
            raise BuildLoopError("task receipt path escapes the repository")
        relative = target.relative_to(root.resolve()).as_posix()
        if relative.startswith(
            (".context/proposals/", ".context/audits/", ".context/cache/")
        ):
            raise BuildLoopError(
                "task evidence must survive disposable workspace retirement"
            )
        if row.get("deleted") is True:
            if target.exists() or row.get("sha256") is not None:
                raise BuildLoopError("deleted artifact no longer matches the receipt")
        elif hashlib.sha256(target.read_bytes()).hexdigest() != row["sha256"]:
            raise BuildLoopError(f"task artifact/evidence changed: {relative}")


def _validate_check(receipt: dict, item: ChecklistItem) -> None:
    """Shape-check a free-form ``check`` block. A declared check's claim is ignored."""
    check = receipt.get("check")
    if item.check or check is None:
        return
    if not isinstance(check, dict) or not isinstance(check.get("command"), str):
        raise BuildLoopError("receipt check must be an object with a string command")
    exit_code = check.get("exit_code")
    # bool is an int subclass; "0" must not pass as success.
    if type(exit_code) is not int:
        raise BuildLoopError(
            "receipt check must be an object with an integer exit_code"
        )
    if exit_code != 0:
        raise BuildLoopError(f"receipt check failed with exit_code {exit_code}")
