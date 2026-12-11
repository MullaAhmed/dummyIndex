"""Gate block text routes the agent to per-feature verify, then a bare stamp."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dummyindex.context.drift import DriftReport
from dummyindex.context.reconcile_gate import (
    render_advisory_block,
    render_block,
    render_multi_block,
)


def _report() -> DriftReport:
    return DriftReport(rows=(), drifted_features=("auth",))


def _assert_wording(reason: str) -> None:
    assert "reconcile-stamp --feature" in reason
    # Without --path, drift-ack reads mtime rows and can record nothing.
    assert "drift-ack --feature <" in reason
    assert "--path <file>" in reason
    assert "just run" not in reason


@pytest.mark.unit
def test_render_block_routes_to_per_feature_verify(tmp_path: Path) -> None:
    _assert_wording(json.loads(render_block(_report()))["reason"])


@pytest.mark.unit
def test_render_multi_block_routes_to_per_feature_verify(tmp_path: Path) -> None:
    out = render_multi_block(((tmp_path, _report()),), base=tmp_path)
    _assert_wording(json.loads(out)["reason"])


@pytest.mark.unit
def test_render_advisory_block_routes_to_per_feature_verify(tmp_path: Path) -> None:
    out = render_advisory_block(((tmp_path, _report()),), base=tmp_path)
    _assert_wording(json.loads(out)["reason"])
