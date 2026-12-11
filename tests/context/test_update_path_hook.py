"""Lane C T3: a failed SessionStart upgrade is announced, not swallowed."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.hooks_requirements import (
    REQUIREMENTS_SENTINEL,
    UPGRADE_FAILED_LINE,
    install_requirements_hooks,
)

pytestmark = pytest.mark.integration

_CLI_VERSION = "0.39.0"


@pytest.fixture
def native_sh() -> str:
    shell = shutil.which("sh")
    if shell:
        return shell
    git = shutil.which("git")
    if git:
        bash = Path(git).parent.parent / "bin" / "bash.exe"
        if bash.is_file():
            return str(bash)
    pytest.skip("native POSIX shell unavailable")


def _upgrade_command(settings: Path) -> str:
    data = json.loads(settings.read_text(encoding="utf-8"))
    (command,) = [
        h["command"]
        for entry in data["hooks"]["SessionStart"]
        for h in entry["hooks"]
        if REQUIREMENTS_SENTINEL in h["command"]
    ]
    return command


def _fake_cli(bin_dir: Path, body: str) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    fake = bin_dir / "dummyindex"
    fake.write_text(f"#!/bin/sh\n{body}", encoding="utf-8", newline="")
    fake.chmod(0o755)


def _run_hook(native_sh: str, tmp_path: Path, body: str) -> subprocess.CompletedProcess:
    root = tmp_path / "repo"
    (root / ".context").mkdir(parents=True)
    (root / ".context/meta.json").write_text(
        '{"dummyindex_version": "0.30.0"}\n', encoding="utf-8"
    )
    settings = tmp_path / "settings.json"
    install_requirements_hooks(settings, cli_version=_CLI_VERSION)
    bin_dir = tmp_path / "bin"
    _fake_cli(bin_dir, body)
    env = {
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "HOME": tmp_path.joinpath("home").as_posix(),
        "CLAUDE_CONFIG_DIR": tmp_path.joinpath("claude-config").as_posix(),
        "CLAUDE_PROJECT_DIR": root.as_posix(),
    }
    return subprocess.run(
        [native_sh, "-c", _upgrade_command(settings)],
        input="{}\n",
        text=True,
        capture_output=True,
        env=env,
        cwd=root,
        check=False,
    )


def test_failed_upgrade_prints_banner_and_error(native_sh: str, tmp_path: Path) -> None:
    body = (
        'case "$2" in upgrade) echo "error: refresh boom" >&2; exit 1;; esac\nexit 0\n'
    )
    result = _run_hook(native_sh, tmp_path, body)

    assert result.returncode == 0
    assert UPGRADE_FAILED_LINE in result.stdout
    assert "error: refresh boom" in result.stdout


def test_passing_upgrade_prints_no_banner(native_sh: str, tmp_path: Path) -> None:
    body = (
        'case "$2" in upgrade) echo "dummyindex: upgraded .context/ to '
        f'{_CLI_VERSION}"; exit 0;; esac\n'
        "exit 0\n"
    )
    result = _run_hook(native_sh, tmp_path, body)

    assert f"dummyindex: upgraded .context/ to {_CLI_VERSION}" in result.stdout
    assert UPGRADE_FAILED_LINE not in result.stdout
