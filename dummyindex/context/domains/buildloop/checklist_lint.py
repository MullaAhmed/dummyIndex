"""Lint a parsed checklist for plan-time defects and live-testing steps.

Build checklists must be closeable by an unattended agent. ``lint_items``
rejects every unticked item that lacks a runnable ``<!-- check: -->``, every
GATE, and every deferred item that closeout could not carry. ``live_items``
is the build-time backstop for live steps: a ``<!-- live-ok: <reason> -->``
opts out (false-positive escape), and a deferred item is exempt. Ticked
items are grandfathered. ``parse_checklist`` keeps the HTML comment in
``ChecklistItem.text``.

No ``print`` here — callers own output.
"""

from __future__ import annotations

import re

from dummyindex.context.domains.docguard.citations import cites_disposable

from .models import ChecklistItem, ItemKind

_LIVE_RE = re.compile(
    r"\b(live[- ]tests?|live testing|live (traffic|data|users|api)"
    r"|(on|in) production|production (test|run|smoke|verification)"
    r"|smoke[- ]tests?|manual(ly)? (test|verif\w*|click|check|run)"
    r"|against (production|staging|a live)|real (api|account)s?)\b",
    re.IGNORECASE,
)
_LIVE_OK_RE = re.compile(r"<!--\s*live-ok:\s*\S.*?-->", re.IGNORECASE)


def live_items(items: tuple[ChecklistItem, ...]) -> tuple[ChecklistItem, ...]:
    """Unticked items that mention live testing and carry no ``live-ok``."""
    return tuple(
        it
        for it in items
        if not it.done
        and it.kind is not ItemKind.DEFERRED
        and _LIVE_RE.search(it.text)
        and not _LIVE_OK_RE.search(it.text)
    )


def lint_items(
    items: tuple[ChecklistItem, ...],
) -> tuple[tuple[ChecklistItem, str], ...]:
    """One ``(item, problem)`` per defect on an unticked item; ticked items pass."""
    found: list[tuple[ChecklistItem, str]] = []
    for it in items:
        if it.done:
            continue
        if it.gate:
            found.append(
                (
                    it,
                    "GATE item: decide it now and record the ruling under "
                    "## Decisions in spec.md, or mark it <!-- deferred: <reason> -->",
                )
            )
            continue
        if it.kind is ItemKind.DEFERRED:
            if not it.defer_reason:
                found.append((it, "deferred item has no reason"))
            elif cites_disposable(it.text):
                found.append(
                    (
                        it,
                        "deferred item cites a .context/proposals or "
                        ".context/audits path; closeout cannot carry it",
                    )
                )
            continue
        if not it.check:
            found.append((it, "auto item has no <!-- check: <command> -->"))
        if live_items((it,)):
            found.append(
                (it, "live or manual step: mark it <!-- deferred: <reason> -->")
            )
    return tuple(found)
