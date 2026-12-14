"""Harvest technical-debt markers from a repo's Python source (pure, read-only).

Scans only ``.py`` files in ``detect()``'s ``files["code"]`` (inheriting its
ignore/sensitive exclusions) for ``# TODO:`` / ``# FIXME:`` / ``# HACK:`` /
``# DEBT:`` lines, parsing ``# DEBT: <ceiling>; upgrade: <trigger>``. Rows sort by
``(rel_path, line)`` with repo-relative POSIX paths: byte-identical, no home dir.
"""

from __future__ import annotations

import io
import tokenize
from pathlib import Path

from dummyindex.context.drift import _rel_or_none
from dummyindex.context.pipeline.extract.python_rationale import DEBT_PREFIXES
from dummyindex.context.pipeline.io.detect import detect

from .models import DebtLedger, DebtRow

# Splits a structured marker's ceiling from its upgrade trigger. We split on the
# FIRST occurrence so a trigger that itself contains the substring is preserved.
_UPGRADE_SEP = "; upgrade:"


def harvest_debt(project_root: Path, *, scan_root: Path | None = None) -> DebtLedger:
    """Return the debt ledger for ``project_root`` (Python ``.py`` files only).

    ``scan_root`` (under ``project_root``) limits the walk to one subtree; rows
    keep paths relative to ``project_root``.
    """
    project_root = project_root.resolve()
    walk_root = (scan_root or project_root).resolve()
    # Walk from the project root so its ignore files still apply, then keep
    # only the files under ``walk_root``.
    detection = detect(project_root)
    code_paths = (detection.get("files", {}) or {}).get("code", []) or []

    rows: list[DebtRow] = []
    for raw in code_paths:
        if not raw.endswith(".py"):
            continue
        path = Path(raw)
        rel = _rel_or_none(path, project_root)
        if rel is None or _rel_or_none(path, walk_root) is None:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            # Unreadable / non-UTF-8 (e.g. a binary blob with a .py suffix):
            # skip without raising — a debt scan must never crash the caller.
            continue
        rows.extend(_rows_for_file(rel, text))

    rows.sort(key=lambda row: (row.rel_path, row.line))
    return DebtLedger(rows=tuple(rows))


def _rows_for_file(rel_path: str, text: str) -> list[DebtRow]:
    """Parse every true-comment debt marker in one file's raw text.

    Only real comment tokens count, so a marker-looking line inside a string
    literal is ignored. A file that does not tokenize is skipped.
    """
    found: list[DebtRow] = []
    lines = text.splitlines()
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError):
        return found
    for tok in tokens:
        if tok.type != tokenize.COMMENT:
            continue
        lineno, col = tok.start
        # Count only a comment that starts its own line, as before.
        if lines[lineno - 1][:col].strip():
            continue
        stripped = tok.string.strip()
        prefix = _matching_prefix(stripped)
        if prefix is None:
            continue
        found.append(_parse_marker(rel_path, lineno, stripped, prefix))
    return found


def _matching_prefix(stripped: str) -> str | None:
    """Return the ``DEBT_PREFIXES`` entry this stripped comment line begins with.

    A marker counts only when the stripped line starts with the prefix (which
    begins with ``#``), so a mid-line ``# TODO:`` token, e.g. inside a string, is
    ignored. A string line that itself starts with the prefix is not told apart.
    """
    for prefix in DEBT_PREFIXES:
        if stripped.startswith(prefix):
            return prefix
    return None


def _parse_marker(rel_path: str, line: int, stripped: str, prefix: str) -> DebtRow:
    """Build a :class:`DebtRow` from one matched comment line (never raises).

    ``prefix`` is the matched ``DEBT_PREFIXES`` entry (e.g. ``# DEBT:``); the
    bare marker token is derived from it. Only ``# DEBT:`` carries the structured
    ``; upgrade:`` trigger clause; the other markers are always ``no_trigger``.
    A malformed/empty marker degrades to ``no_trigger`` with an empty ceiling.
    """
    marker = prefix.strip("# :").upper()
    body = stripped[len(prefix) :].strip()

    if marker == "DEBT" and _UPGRADE_SEP in body:
        ceiling_part, _, trigger_part = body.partition(_UPGRADE_SEP)
        ceiling = ceiling_part.strip()
        trigger = trigger_part.strip()
        if trigger:
            return DebtRow(
                rel_path=rel_path,
                line=line,
                marker=marker,
                ceiling=ceiling,
                trigger=trigger,
                no_trigger=False,
            )
        # "; upgrade:" present but empty -> degrade to no-trigger.
        return _no_trigger_row(rel_path, line, marker, ceiling)

    # Plain marker, or a # DEBT: with no upgrade clause -> no trigger.
    return _no_trigger_row(rel_path, line, marker, body)


def _no_trigger_row(rel_path: str, line: int, marker: str, ceiling: str) -> DebtRow:
    return DebtRow(
        rel_path=rel_path,
        line=line,
        marker=marker,
        ceiling=ceiling,
        trigger=None,
        no_trigger=True,
    )
