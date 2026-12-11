"""Line citations are checked in `spec.md` too, and ranges (`path:10-20`) count.

Audit: 90 of 1041 citations in feature docs point past end of file; the checker
read only plan/concerns and its regex matched single lines, but ~75% of the
citations are ranges.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.domains.reality_check import (
    _extract_claims,
    reality_check_feature,
)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("".join(f"l{n}\n" for n in range(1, 6)), "utf-8")
    ctx = root / ".context"
    (ctx / "map").mkdir(parents=True)
    (ctx / "map" / "symbols.json").write_text(
        json.dumps({"schema_version": 1, "symbols": []}), encoding="utf-8"
    )
    (ctx / "map" / "files.json").write_text(
        json.dumps({"schema_version": 1, "files": [{"path": "app.py"}]}),
        encoding="utf-8",
    )
    feat = ctx / "features" / "demo"
    feat.mkdir(parents=True)
    (feat / "feature.json").write_text(
        json.dumps({"feature_id": "demo", "files": ["app.py"]}), encoding="utf-8"
    )
    return ctx


def _statuses(ctx: Path) -> dict[str, str]:
    report = reality_check_feature(ctx, "demo")
    return {f"{c.source_file}:{c.subject}:{c.object}": c.status for c in report.claims}


@pytest.mark.unit
def test_spec_md_line_citations_are_checked(repo: Path) -> None:
    (repo / "features" / "demo" / "spec.md").write_text(
        "Entry at `app.py:3`, stale at `app.py:99`.\n", encoding="utf-8"
    )

    got = _statuses(repo)

    assert got["spec.md:app.py:3"] == "verified"
    assert got["spec.md:app.py:99"] == "contradicted"


@pytest.mark.unit
def test_spec_md_prose_claims_stay_unchecked(repo: Path) -> None:
    """Only line citations are mechanical; intent prose in spec is not."""
    (repo / "features" / "demo" / "spec.md").write_text(
        "`Alpha` calls `Beta` and `Alpha` has method `go`.\n", encoding="utf-8"
    )

    assert reality_check_feature(repo, "demo").claims == ()


@pytest.mark.unit
def test_range_citations_are_extracted_and_verified(repo: Path) -> None:
    (repo / "features" / "demo" / "plan.md").write_text(
        "ok `app.py:2-4`, past end `app.py:3-9`, backwards `app.py:4-2`.\n",
        encoding="utf-8",
    )

    got = _statuses(repo)

    assert got["plan.md:app.py:2-4"] == "verified"
    assert got["plan.md:app.py:3-9"] == "contradicted"
    assert got["plan.md:app.py:4-2"] == "contradicted"


@pytest.mark.unit
def test_range_end_equal_to_line_count_is_in_range(repo: Path) -> None:
    (repo / "features" / "demo" / "concerns.md").write_text(
        "`app.py:1-5` and `app.py:5`.\n", encoding="utf-8"
    )

    got = _statuses(repo)

    assert got["concerns.md:app.py:1-5"] == "verified"
    assert got["concerns.md:app.py:5"] == "verified"


@pytest.mark.unit
def test_extract_keeps_single_line_claims_unchanged() -> None:
    claims = _extract_claims("see `app.py:3`", "plan.md")

    assert [(c.kind, c.subject, c.object) for c in claims] == [
        ("file:line", "app.py", "3")
    ]


@pytest.mark.unit
def test_extract_line_only_filters_other_kinds() -> None:
    text = "`A` calls `B`. See `app.py:2-3`.\n"

    claims = _extract_claims(text, "spec.md", kinds=frozenset({"file:line"}))

    assert [(c.kind, c.object) for c in claims] == [("file:line", "2-3")]
