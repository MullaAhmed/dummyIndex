"""``resolve_model`` surfaces a malformed ``config.json`` instead of hiding it."""

from __future__ import annotations

from pathlib import Path

import pytest

from dummyindex.context.domains.audit import (
    AuditError,
    ModelRequiredError,
    resolve_model,
)


@pytest.mark.unit
def test_resolve_model_surfaces_a_malformed_config(tmp_path: Path) -> None:
    context_dir = tmp_path / ".context"
    context_dir.mkdir()
    (context_dir / "config.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(AuditError) as exc:
        resolve_model(context_dir, None)
    assert not isinstance(exc.value, ModelRequiredError)
    assert "config.json" in str(exc.value)
