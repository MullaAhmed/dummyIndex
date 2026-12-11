"""Install, uninstall and the link sweep remove retired skill families."""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

from dummyindex.context.installer import install, uninstall
from dummyindex.context.installer.common import PACKAGE_VERSION, LinkMode
from dummyindex.context.installer.link import (
    relative_link_value,
    remove_dangling_family_links,
)
from dummyindex.context.installer.ownership import sync_family

_RETIRED = "dummyindex-retired-fixture"


@pytest.fixture(autouse=True)
def _fake_retired(monkeypatch: pytest.MonkeyPatch) -> None:
    # Each consumer binds the tuple at import, so patch every binding. The
    # package re-exports `uninstall`, hence `import_module` for the modules.
    for name in ("uninstall", "install.orchestrate", "link.sweep"):
        module = importlib.import_module(f"dummyindex.context.installer.{name}")
        monkeypatch.setattr(module, "_RETIRED_SKILLS", (_RETIRED,))


def _family(root: Path, host: str) -> Path:
    return root / host / "skills" / _RETIRED


def _write_family(root: Path, host: str) -> Path:
    directory = _family(root, host)
    sync_family(
        directory,
        {"SKILL.md": "body\n", "notes.md": "notes\n"},
        family=_RETIRED,
        version=PACKAGE_VERSION,
    )
    return directory


def _install(root: Path, link_mode: LinkMode = LinkMode.COPY) -> None:
    install(scope="project", project_dir=root, skill_only=True, link_mode=link_mode)


@pytest.mark.integration
def test_install_removes_a_pristine_retired_family(tmp_path: Path) -> None:
    claude = _write_family(tmp_path, ".claude")
    agents = _write_family(tmp_path, ".agents")

    _install(tmp_path)

    assert not claude.exists()
    assert not agents.exists()


@pytest.mark.integration
def test_uninstall_removes_a_pristine_retired_family(tmp_path: Path) -> None:
    claude = _write_family(tmp_path, ".claude")
    agents = _write_family(tmp_path, ".agents")

    uninstall(scope="project", project_dir=tmp_path)

    assert not claude.exists()
    assert not agents.exists()


@pytest.mark.integration
def test_edited_retired_file_is_kept_and_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    claude = _write_family(tmp_path, ".claude")
    (claude / "SKILL.md").write_text("my edit\n", encoding="utf-8")

    _install(tmp_path)  # a kept leftover must not fail the install

    assert (claude / "SKILL.md").read_text(encoding="utf-8") == "my edit\n"
    assert not (claude / "notes.md").exists()
    assert f"skill preserved -> {claude}" in capsys.readouterr().out


@pytest.mark.integration
def test_link_mode_removes_owned_alias_and_canonical_folder(
    real_symlinks: None, tmp_path: Path
) -> None:
    agents = _write_family(tmp_path, ".agents")
    alias = _family(tmp_path, ".claude")
    alias.parent.mkdir(parents=True)
    alias.symlink_to(relative_link_value(_RETIRED), target_is_directory=True)

    _install(tmp_path, LinkMode.LINK)

    assert not alias.is_symlink()
    assert not alias.exists()
    assert not agents.exists()


@pytest.mark.integration
def test_dangling_link_sweep_removes_a_retired_alias(
    real_symlinks: None, tmp_path: Path
) -> None:
    alias = _family(tmp_path, ".claude")
    alias.parent.mkdir(parents=True)
    alias.symlink_to(relative_link_value(_RETIRED), target_is_directory=True)

    removed = remove_dangling_family_links(tmp_path)

    assert removed == (alias,)
    assert not alias.is_symlink()
