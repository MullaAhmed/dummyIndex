"""GC candidates beyond proposals/audits/equipment: ``features/<id>/council/``.

Council drafts and critiques pile up with no owner. They surface as ``COUNCIL``
candidates; this stage only enumerates and judges. Deleting stays a user-confirmed
step that no verb performs yet, so ``delete_workspace`` must refuse the kind.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dummyindex.context.domains.gc import Recommendation, recommend
from dummyindex.context.domains.gc.enumerate import enumerate_candidates
from dummyindex.context.domains.gc.enums import CandidateKind
from dummyindex.context.domains.gc.errors import GcTargetError
from dummyindex.context.domains.gc.models import Candidate
from dummyindex.context.domains.gc.scan import scan
from dummyindex.context.domains.gc.signals import classify
from dummyindex.context.domains.proposals.retirement import receipt_path

pytestmark = pytest.mark.unit

COUNCIL = CandidateKind.COUNCIL


def _council(context_dir: Path, feature: str, **files: str) -> Path:
    directory = context_dir / "features" / feature / "council"
    directory.mkdir(parents=True, exist_ok=True)
    for name, text in (files or {"01-dev-draft.md": "draft\n"}).items():
        (directory / name).write_text(text, encoding="utf-8")
    return directory


@pytest.fixture
def context_dir(tmp_path: Path) -> Path:
    ctx = tmp_path / ".context"
    ctx.mkdir()
    return ctx


def _council_candidates(context_dir: Path) -> list[Candidate]:
    return [c for c in enumerate_candidates(context_dir) if c.kind is COUNCIL]


def test_council_dir_is_a_candidate(context_dir: Path) -> None:
    _council(context_dir, "build-loop")
    (cand,) = _council_candidates(context_dir)
    assert (cand.slug, cand.rel_path) == ("build-loop", "features/build-loop/council")


def test_one_candidate_per_feature_sorted(context_dir: Path) -> None:
    _council(context_dir, "zeta")
    _council(context_dir, "alpha")
    assert [c.slug for c in _council_candidates(context_dir)] == ["alpha", "zeta"]


def test_feature_named_council_is_not_itself_a_candidate(context_dir: Path) -> None:
    feature = context_dir / "features" / "council"
    feature.mkdir(parents=True)
    (feature / "spec.md").write_text("spec\n", encoding="utf-8")
    assert _council_candidates(context_dir) == []
    _council(context_dir, "council")  # its own scratch dir is still a candidate
    (cand,) = _council_candidates(context_dir)
    assert cand.rel_path == "features/council/council"


def test_log_only_dir_is_not_a_candidate(context_dir: Path) -> None:
    # _council-log.json is gitignored live state, not a draft worth retiring.
    _council(context_dir, "x", **{"_council-log.json": "[]\n"})
    assert _council_candidates(context_dir) == []


def test_sentinel_feature_dirs_and_missing_features_root(context_dir: Path) -> None:
    assert _council_candidates(context_dir) == []
    _council(context_dir, "_scratch")
    _council(context_dir, ".hidden")
    assert _council_candidates(context_dir) == []


def test_council_file_instead_of_dir_is_ignored(context_dir: Path) -> None:
    feature = context_dir / "features" / "odd"
    feature.mkdir(parents=True)
    (feature / "council").write_text("not a dir\n", encoding="utf-8")
    assert _council_candidates(context_dir) == []


def test_signals_count_files_and_size(context_dir: Path) -> None:
    _council(
        context_dir,
        "f",
        **{"01-dev-draft.md": "a" * 1500, "10-critiques.md": "b" * 548},
    )
    (cand,) = _council_candidates(context_dir)
    signals = classify(cand, context_dir, context_dir.parent)
    assert "files-2" in signals
    assert "size-2kb" in signals


def _candidate(slug: str = "f", **fields) -> Candidate:
    return Candidate(
        kind=COUNCIL, slug=slug, rel_path=f"features/{slug}/council", **fields
    )


def test_recent_council_is_kept_old_one_reviewed(context_dir: Path) -> None:
    rec, _ = recommend(_candidate(age_days=3), context_dir)
    assert rec is Recommendation.KEEP
    rec, reason = recommend(_candidate(age_days=90), context_dir)
    assert rec is Recommendation.REVIEW
    assert "90" in reason
    rec, _ = recommend(_candidate(age_days=None), context_dir)
    assert rec is Recommendation.KEEP


def test_recommend_never_deletes_council_even_with_audit_receipt(
    context_dir: Path,
) -> None:
    # A feature id equal to an audit slug must not borrow that audit's receipt.
    receipt = receipt_path(context_dir, "audit", "f")
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text("{}", encoding="utf-8")
    rec, _ = recommend(_candidate("f", age_days=400), context_dir)
    assert rec is not Recommendation.DELETE


def test_delete_workspace_refuses_council_and_removes_nothing(
    context_dir: Path,
) -> None:
    from dummyindex.context.domains.gc import delete_workspace

    directory = _council(context_dir, "f")
    audit = context_dir / "audits" / "f"  # same slug must never be reached
    audit.mkdir(parents=True)
    (audit / "audit.json").write_text("{}\n", encoding="utf-8")
    for dry_run in (True, False):
        with pytest.raises(GcTargetError):
            delete_workspace(context_dir, kind=COUNCIL, slug="f", dry_run=dry_run)
    assert directory.is_dir() and audit.is_dir()


def test_scan_reports_council_with_recommendation(context_dir: Path) -> None:
    _council(context_dir, "f")
    report = scan(context_dir, context_dir.parent)
    (cand,) = [c for c in report.candidates if c.kind is COUNCIL]
    assert cand.recommendation == Recommendation.KEEP.value
    assert any(s.startswith("files-") for s in cand.signals)
