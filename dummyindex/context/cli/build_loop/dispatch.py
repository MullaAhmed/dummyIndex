"""`dummyindex context build --proposal S <verb>`: checklist state for grounded execution.

Wire-only over ``buildloop``; dispatch and verify-before-tick live in the
``dummyindex-build`` skill. One verb per call: ``--next`` / ``--next-wave`` (see
``waves``), ``--check ITEM`` (runs the declared check, then ticks), ``--skip ITEM --reason WHY``
(close as ``- [~]``), ``--defer ITEM --reason WHY`` (park as ``<!-- deferred -->``),
``--lint [--json]`` (plan-time structural check), ``--status``, ``--closeout FILE``.
``--route K=V`` (repeatable, validated) overrides the proposal's routing block for the
read verbs. The first successful mutation moves ``planned`` proposals to ``in_progress``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from dummyindex.context.domains.buildloop import ChecklistItem
from dummyindex.context.domains.proposals.store import mark_in_progress

from ..common import resolve_context_root, usage_error
from .waves import (
    RECONCILE_HINT,
    _resolve_routing_or_report,
    do_next,
    do_next_wave,
    resolved_auto_recouncil,
)


def pull_flag_value(rest: list[str], name: str) -> tuple[str | None, list[str]]:
    """Strip a single ``--name VALUE`` / ``--name=VALUE`` out of ``rest``.

    Returns ``(value_or_None, remaining)``. Local to this subcommand so we
    never mutate the shared ``_FLAGS_TAKING_VALUE`` table in ``_common``.
    """
    value: str | None = None
    out: list[str] = []
    i = 0
    long_flag = f"--{name}"
    eq_prefix = f"--{name}="
    while i < len(rest):
        a = rest[i]
        if a == long_flag and i + 1 < len(rest):
            value = rest[i + 1]
            i += 2
        elif a.startswith(eq_prefix):
            value = a.split("=", 1)[1]
            i += 1
        else:
            out.append(a)
            i += 1
    return value, out


def pull_route_flags(rest: list[str]) -> tuple[list[str], list[str]]:
    """Collect repeatable ``--route VALUE`` / ``--route=VALUE`` tokens.

    Returns ``(values, remaining)``. Local to this subcommand (like
    :func:`pull_flag_value`) because ``--route`` is repeatable — one
    routing role per token — which the single-value helper can't express.
    """
    values: list[str] = []
    out: list[str] = []
    i = 0
    while i < len(rest):
        a = rest[i]
        if a == "--route" and i + 1 < len(rest):
            values.append(rest[i + 1])
            i += 2
        elif a.startswith("--route="):
            values.append(a.split("=", 1)[1])
            i += 1
        else:
            out.append(a)
            i += 1
    return values, out


def run(args: list[str]) -> int:
    from dummyindex.context.domains.buildloop import (
        BuildLoopError,
        parse_checklist,
        parse_route_flags,
    )

    # Parse flags locally. We do NOT use `parse_path_and_root` here because
    # `--status` is one of this subcommand's boolean verbs but is also in the
    # shared `_FLAGS_TAKING_VALUE` table (council-log's `--status STATE`), so the
    # shared parser would swallow the token after `--status` (e.g. `--root`).
    rest = list(args)
    root_value, rest = pull_flag_value(rest, "root")
    proposal, rest = pull_flag_value(rest, "proposal")
    check_value, rest = pull_flag_value(rest, "check")
    skip_value, rest = pull_flag_value(rest, "skip")
    defer_value, rest = pull_flag_value(rest, "defer")
    reason_value, rest = pull_flag_value(rest, "reason")
    closeout_value, rest = pull_flag_value(rest, "closeout")
    receipt_value, rest = pull_flag_value(rest, "receipt")
    timeout_value, rest = pull_flag_value(rest, "check-timeout")
    route_tokens, rest = pull_route_flags(rest)

    as_json = "--json" in rest
    rest = [a for a in rest if a != "--json"]
    # List membership is exact-token, so `--next-wave` never aliases `--next`.
    want_wave = "--next-wave" in rest
    rest = [a for a in rest if a != "--next-wave"]
    want_next = "--next" in rest
    rest = [a for a in rest if a != "--next"]
    want_status = "--status" in rest
    rest = [a for a in rest if a != "--status"]
    want_lint = "--lint" in rest
    rest = [a for a in rest if a != "--lint"]

    if rest:
        return usage_error("build", f"unknown argument(s) for `build`: {rest}")

    if not proposal:
        return usage_error("build", "build requires --proposal <slug>")

    # `--reason` only travels with `--skip`; a skip without a reason would be
    # the bare-tick misreport this verb exists to prevent.
    if skip_value is not None and not (reason_value or "").strip():
        return usage_error(
            "build",
            'build --skip requires --reason "<why>" (the annotation '
            "recorded in checklist.md)",
        )
    if defer_value is not None and not (reason_value or "").strip():
        return usage_error(
            "build",
            'build --defer requires --reason "<why>" (the deferred marker text)',
        )
    if reason_value is not None and not (skip_value or defer_value or check_value):
        return usage_error(
            "build", "--reason requires --skip, --defer, or --check <GATE item>"
        )
    if receipt_value is not None and check_value is None:
        return usage_error("build", "--receipt requires --check <task-id>")
    if timeout_value is not None:
        if check_value is None:
            return usage_error("build", "--check-timeout requires --check <task-id>")
        if not (timeout_value.isdecimal() and int(timeout_value) > 0):
            return usage_error("build", "--check-timeout needs whole seconds above 0")

    verbs = sum(
        (
            want_next,
            want_wave,
            check_value is not None,
            skip_value is not None,
            defer_value is not None,
            want_status,
            want_lint,
            closeout_value is not None,
        )
    )
    if verbs == 0:
        return usage_error(
            "build",
            "build requires one verb: --next, --next-wave, "
            '--check <item>, --skip <item> --reason "<why>", '
            '--defer <item> --reason "<why>", --lint, or --status',
        )
    if verbs > 1:
        return usage_error(
            "build",
            "build takes exactly one verb "
            "(--next | --next-wave | --check | --skip | --defer | --lint | --status)",
        )
    # Routing is a read-verb concern (frontier payloads + status disclosure):
    # a route override on --check/--skip would silently do nothing.
    if route_tokens and not (want_next or want_wave or want_status):
        return usage_error(
            "build",
            "--route applies to --next, --next-wave, and --status",
        )
    try:
        route_override = parse_route_flags(route_tokens)
    except BuildLoopError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    explicit_root = Path(root_value) if root_value else None
    out_root = resolve_context_root(Path("."), explicit_root=explicit_root)
    context_dir = out_root / ".context"
    proposal_dir = context_dir / "proposals" / proposal
    checklist_path = proposal_dir / "checklist.md"

    if closeout_value is not None:
        from dummyindex.context.domains.proposals import (
            CloseoutError,
            ProposalSlugError,
            closeout_from_file,
        )

        try:
            receipt = closeout_from_file(
                context_dir, "proposal", proposal, Path(closeout_value)
            )
        except (CloseoutError, ProposalSlugError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(
            json.dumps(receipt, indent=2)
            if as_json
            else f"build closeout [{proposal}]: {receipt['state']}; {len(receipt['pending_verification'])} pending verification"
        )
        return 0

    try:
        items = parse_checklist(checklist_path)
    except BuildLoopError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if want_lint:
        return _do_lint(items, proposal, as_json=as_json)
    if check_value is not None:
        from dummyindex.context.domains.buildloop.checklist import find_item

        try:
            target = find_item(items, check_value)
        except BuildLoopError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        ruling = " ".join((reason_value or "").split())
        if target.gate and not ruling:
            print(
                'error: GATE item needs --reason "<ruling>" (recorded in the tick record)',
                file=sys.stderr,
            )
            return 2
        refused = receipt_value is not None and target.defer_reason is not None
        if target.check and not target.done and not refused:
            print(f"build check: running {target.check}", file=sys.stderr)
        rc = _mutated(
            _do_check(checklist_path, check_value, receipt_value, timeout_value),
            context_dir,
            proposal,
        )
        if rc == 0 and target.gate:
            _record_ruling(checklist_path.parent / "checks.json", target.item_id, ruling)
        return rc
    if skip_value is not None:
        return _mutated(
            _do_skip(checklist_path, skip_value, reason_value or ""),
            context_dir,
            proposal,
        )
    if defer_value is not None:
        return _mutated(
            _do_defer(checklist_path, defer_value, reason_value or ""),
            context_dir,
            proposal,
        )
    if want_status:
        return _do_status(
            items,
            proposal,
            proposal_dir,
            context_dir=context_dir,
            as_json=as_json,
            route_override=route_override,
        )
    handler = do_next_wave if want_wave else do_next
    return handler(
        items,
        proposal,
        proposal_dir,
        context_dir,
        as_json=as_json,
        route_override=route_override,
    )


def _record_ruling(path: Path, item_id: str, ruling: str) -> None:
    """Keep the GATE decision beside the tick record (checks.json, keyed by task ID)."""
    from dummyindex.context.shared.atomic_io import write_text_atomic

    stored = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    record = stored.get(item_id, {"task_id": item_id})
    record["gate_ruling"] = ruling
    stored[item_id] = record
    write_text_atomic(path, json.dumps(stored, indent=2, sort_keys=True) + "\n")


def _mutated(rc: int, context_dir: Path, proposal: str) -> int:
    """A successful tick moves a planned proposal to in_progress (never fails the tick)."""
    if rc == 0:
        mark_in_progress(context_dir, proposal)
    return rc


def _do_defer(checklist_path: Path, key: str, reason: str) -> int:
    from dummyindex.context.domains.buildloop import BuildLoopError, defer_item

    try:
        item = defer_item(checklist_path, key, reason)
    except BuildLoopError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"build defer: [ ] #{item.index} {item.text}")
    return 0


def _do_lint(items: tuple[ChecklistItem, ...], proposal: str, *, as_json: bool) -> int:
    from dummyindex.context.domains.buildloop.checklist_lint import lint_items

    problems = lint_items(items)
    ok = not problems
    if as_json:
        print(
            json.dumps(
                {
                    "proposal": proposal,
                    "ok": ok,
                    "problems": [
                        {
                            "index": it.index,
                            "task_id": it.item_id,
                            "text": it.text,
                            "problem": problem,
                        }
                        for it, problem in problems
                    ],
                },
                indent=2,
            )
        )
        return 0 if ok else 2
    if ok:
        print(f"build lint [{proposal}]: ok")
        return 0
    for it, problem in problems:
        print(f"  #{it.index} {it.item_id}: {problem}", file=sys.stderr)
    return 2


def _do_check(
    checklist_path: Path,
    key: str,
    receipt_value: str | None = None,
    timeout_value: str | None = None,
) -> int:
    from dummyindex.context.domains.buildloop import BuildLoopError
    from dummyindex.context.domains.buildloop.check_runner import (
        DEFAULT_CHECK_TIMEOUT,
    )
    from dummyindex.context.domains.buildloop.errors import CheckFailedError
    from dummyindex.context.domains.buildloop.receipts import (
        check_by_running,
        check_with_receipt,
    )

    timeout = int(timeout_value) if timeout_value else DEFAULT_CHECK_TIMEOUT
    try:
        item = (
            check_with_receipt(
                checklist_path, key, Path(receipt_value), timeout=timeout
            )
            if receipt_value
            else check_by_running(checklist_path, key, timeout=timeout)
        )
    except CheckFailedError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except BuildLoopError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"build check: [x] #{item.index} {item.text}")
    return 0


def _do_skip(checklist_path: Path, key: str, reason: str) -> int:
    from dummyindex.context.domains.buildloop import BuildLoopError, skip_item

    try:
        item = skip_item(checklist_path, key, reason)
    except BuildLoopError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"build skip: [~] #{item.index} {item.text}")
    return 0


def _do_status(
    items: tuple[ChecklistItem, ...],
    proposal: str,
    proposal_dir: Path,
    *,
    context_dir: Path,
    as_json: bool,
    route_override: dict[str, str] | None = None,
) -> int:
    from dummyindex.context.domains.buildloop import (
        counts,
        deferred_items,
        open_items,
    )

    routing = _resolve_routing_or_report(proposal_dir, route_override)
    if routing is None:
        return 2

    done, total = counts(items)
    deferred = deferred_items(items)
    complete = total > 0 and not open_items(items)
    # Surface the resolved closing-phase policy so the conductor honours it
    # without re-reading config (config schema v5 `build.auto_recouncil`).
    auto_recouncil = resolved_auto_recouncil(context_dir)
    if as_json:
        payload = {
            "proposal": proposal,
            "done": done,
            "total": total,
            "complete": complete,
            "deferred": [
                {"task_id": it.item_id, "text": it.text, "reason": it.defer_reason}
                for it in deferred
            ],
            "routing": routing,
            "auto_recouncil": auto_recouncil,
            "next_step": RECONCILE_HINT if complete else None,
        }
        print(json.dumps(payload, indent=2))
        return 0
    deferred_note = f", {len(deferred)} deferred" if deferred else ""
    print(f"build status [{proposal}]: {done}/{total} done{deferred_note}")
    # Effective-model disclosure: the answer to "what models would be used?",
    # printed without being asked (silent when the proposal is unrouted).
    if routing:
        print("models: " + " ".join(f"{k}={v}" for k, v in routing.items()))
    print(f"  auto_recouncil: {'on' if auto_recouncil else 'off'}")
    if complete:
        if auto_recouncil:
            print(
                "all items checked — close the loop with the installed dummyindex "
                f"skill's reconcile procedure, starting from:\n  {RECONCILE_HINT}"
            )
        else:
            print(
                "all items checked — auto_recouncil is OFF (--no-recouncil): "
                "the maintain loop is skipped; report the pending count left "
                "behind (`dummyindex context maintain plan`)."
            )
    return 0
