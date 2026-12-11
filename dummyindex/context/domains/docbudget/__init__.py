"""docbudget: word-budget ratchet for authored `.context/` docs and packaged skills.

Public surface: ``measure``, ``scan``, ``read_ratchet``, ``format_ratchet``,
``check``, ``update_ratchet``, ``reseed``, ``write_ratchet``, ``drop_entries``, ``BudgetGroup``, ``BudgetViolation``,
``UpdateResult``, ``StyleViolation``, ``lint_text``, ``count_violations``.
"""

from __future__ import annotations

from .enums import BudgetGroup
from .models import BudgetViolation, UpdateResult
from .ratchet import (
    check,
    drop_entries,
    format_ratchet,
    measure,
    read_ratchet,
    read_ratchet_ruleset,
    reseed,
    reseed_stale_style,
    scan,
    update_ratchet,
    write_ratchet,
)
from .style import StyleViolation, count_violations, lint_text

__all__ = [
    "BudgetGroup",
    "BudgetViolation",
    "StyleViolation",
    "UpdateResult",
    "count_violations",
    "lint_text",
    "check",
    "drop_entries",
    "format_ratchet",
    "measure",
    "read_ratchet",
    "read_ratchet_ruleset",
    "reseed",
    "reseed_stale_style",
    "scan",
    "update_ratchet",
    "write_ratchet",
]
