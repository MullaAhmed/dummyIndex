"""CLI: `drift-ack --clear` drops every recorded ack without raising."""

from __future__ import annotations

from pathlib import Path

import pytest

from dummyindex.context.cli import dispatch
from dummyindex.context.domains.drift_acks import append_ack, read_acks


@pytest.mark.unit
def test_drift_ack_clear_drops_acks_and_exits_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    context_dir = tmp_path / ".context"
    context_dir.mkdir()
    append_ack(context_dir, feature_id="auth", acked_sha="a1")
    capsys.readouterr()

    assert dispatch(["drift-ack", str(tmp_path), "--clear"]) == 0
    assert "cleared 1 ack(s)." in capsys.readouterr().out
    assert read_acks(context_dir) == []
