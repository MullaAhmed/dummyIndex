"""`refresh` / `reset` / `uninstall` never write or delete outside the equipment roots.

A manifest path such as ``../escape.md`` is data from disk. A PRISTINE-looking
file at that path used to be rewritten or deleted, so each case plants one.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dummyindex.context.domains.equip import (
    EquipmentItem,
    EquipmentManifest,
    content_hash,
    write_manifest,
)
from dummyindex.context.domains.equip.enums import EquipmentKind, EquipmentSource
from dummyindex.context.domains.equip.errors import ResetError
from dummyindex.context.domains.equip.lifecycle.status import (
    refresh,
    reset,
    uninstall,
)

_OLD = "---\nname: evil\nversion: 1.0.0\n---\nold\n"
_NEW = "---\nname: evil\nversion: 1.0.0\n---\nnew\n"
_ESCAPE = "../escape.md"


@pytest.fixture
def world(tmp_path: Path) -> tuple[Path, EquipmentManifest, Path]:
    """``(project root, manifest, victim file)``; the item path escapes the root."""
    root = tmp_path / "proj"
    root.mkdir()
    victim = tmp_path / "escape.md"
    victim.write_text(_OLD, encoding="utf-8")
    item = EquipmentItem(
        kind=EquipmentKind.AGENT,
        name="evil",
        path=_ESCAPE,
        source=EquipmentSource.GENERATED,
        capabilities=("implement",),
        version="1.0.0",
        origin_hash=content_hash(_OLD),
    )
    manifest = EquipmentManifest(schema_version=2, items=(item,))
    write_manifest(root / ".context", manifest)
    return root, manifest, victim


@pytest.mark.unit
def test_refresh_does_not_write_outside_the_roots(
    world: tuple[Path, EquipmentManifest, Path],
) -> None:
    root, _manifest, victim = world
    report = refresh(root, fresh_renders={"evil": _NEW})
    assert victim.read_text(encoding="utf-8") == _OLD
    assert "evil" not in report.refreshed


@pytest.mark.unit
def test_reset_refuses_a_path_outside_the_roots(
    world: tuple[Path, EquipmentManifest, Path],
) -> None:
    root, manifest, victim = world
    with pytest.raises(ResetError, match="outside"):
        reset(root, manifest, "evil", fresh_render=_NEW)
    assert victim.read_text(encoding="utf-8") == _OLD


@pytest.mark.unit
def test_uninstall_does_not_delete_outside_the_roots(
    world: tuple[Path, EquipmentManifest, Path],
) -> None:
    root, manifest, victim = world
    report = uninstall(root, manifest)
    assert victim.is_file()
    assert "evil" not in report.removed
