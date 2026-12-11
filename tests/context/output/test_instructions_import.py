"""Importing output.instructions in a fresh process must not hit a circular import."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

_REPO = Path(__file__).resolve().parents[3]


def test_instructions_imports_in_fresh_process() -> None:
    result = subprocess.run(
        [sys.executable, "-c", "import dummyindex.context.output.instructions"],
        cwd=_REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
