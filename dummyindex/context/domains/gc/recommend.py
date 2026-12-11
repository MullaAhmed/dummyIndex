"""Deterministic pre-council recommendation per GC candidate.

Pure function: reads the ``Candidate`` fields and two receipt file-existence
checks, never ``retirement_block``. The council's ``Disposition`` stays the
decision of record.
"""

from __future__ import annotations

from pathlib import Path

from ..proposals.retirement import receipt_path
from .constants import PROPOSAL_KINDS, STALE_AGE_DAYS
from .enums import CandidateKind, Recommendation
from .models import Candidate


def recommend(candidate: Candidate, context_dir: Path) -> tuple[Recommendation, str]:
    """Return ``(recommendation, one-line reason)``; first matching rule wins."""
    if candidate.kind is CandidateKind.EQUIPMENT:
        return _recommend_equipment(candidate)
    if candidate.kind is CandidateKind.COUNCIL:
        return _recommend_council(candidate)
    is_proposal = candidate.kind is CandidateKind.PROPOSAL
    kind = "proposal" if candidate.kind in PROPOSAL_KINDS else "audit"
    receipt = receipt_path(context_dir, kind, candidate.slug)
    pending = receipt.with_suffix(".pending.json")
    signals = candidate.signals

    # A settled checklist under `in_progress` falls through to the CLOSE rule below.
    if (
        is_proposal
        and candidate.status == "in_progress"
        and "checklist-complete" not in signals
    ):
        return Recommendation.KEEP, "build in progress"
    if pending.exists():
        return Recommendation.REVIEW, "interrupted closeout; review and resume"
    if receipt.exists():
        return Recommendation.DELETE, "closeout receipt recorded"
    if is_proposal and "orphan-empty" in signals:
        return Recommendation.DELETE, "scaffold never authored"
    if is_proposal and "checklist-complete" in signals:
        return Recommendation.CLOSE, "checklist complete"
    if candidate.kind == CandidateKind.AUDIT and "report-written" in signals:
        return Recommendation.CLOSE, "audit report written"
    if candidate.kind == CandidateKind.ARCHIVED:
        return Recommendation.REVIEW, "archived workspace"
    if (
        candidate.kind in (CandidateKind.PROPOSAL, CandidateKind.AUDIT)
        and candidate.age_days is not None
        and candidate.age_days >= STALE_AGE_DAYS
    ):
        return Recommendation.REVIEW, f"stale: {candidate.age_days} days old"
    return Recommendation.KEEP, "active or unfinished"


def _recommend_council(candidate: Candidate) -> tuple[Recommendation, str]:
    """Council scratch has no receipt and is never auto-DELETE; age alone asks for review."""
    age = candidate.age_days
    if age is not None and age >= STALE_AGE_DAYS:
        return Recommendation.REVIEW, f"stale council scratch: {age} days old"
    return Recommendation.KEEP, "recent council run"


def _recommend_equipment(candidate: Candidate) -> tuple[Recommendation, str]:
    """Equipment carries no receipt; ``enumerate`` already set its signal tags."""
    signals = set(candidate.signals)
    if "task-unreferenced" in signals:
        return Recommendation.REVIEW, "task item without refs"
    if "unresolvable-ref" in signals:
        return Recommendation.REVIEW, "task ref cannot be resolved"
    if "task-finished" in signals:
        if "pristine" in signals and not signals & {"evolved", "sourced"}:
            return Recommendation.DELETE, "task finished; pristine copy"
        return Recommendation.REVIEW, "task finished; edited, evolved or sourced"
    return Recommendation.REVIEW, "legacy specialist the baseline does not produce"
