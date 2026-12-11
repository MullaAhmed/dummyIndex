"""Typed exception for `context.buildloop` operations."""

from __future__ import annotations


class BuildLoopError(Exception):
    """Raised when checklist parsing / flipping or task→equipment mapping
    can't safely complete (missing checklist, ambiguous item key, etc.)."""


class CheckFailedError(BuildLoopError):
    """A declared check did not exit 0, or its program was not found."""
