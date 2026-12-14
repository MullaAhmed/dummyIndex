"""Run an item's declared ``<!-- check: -->`` command and measure the outcome.

POSIX runs it through ``/bin/sh``. Windows never uses ``cmd.exe``, whose quoting
and ``;`` differ and can pass a failing check. A plain command runs directly;
shell syntax, a builtin or an unknown program goes to Git Bash.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import shlex
import shutil
import signal
import subprocess
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from .errors import BuildLoopError, CheckFailedError
from .windows_job import ProcessJob

DEFAULT_CHECK_TIMEOUT = 600
_TAIL_LINES = 40
_TAIL_BYTES = 16_384
_SHELL_OPERATORS = frozenset(";&|<>()")
_EXPANSIONS = frozenset("$`")
_WSL_DIRS = frozenset({"system32", "sysnative", "windowsapps"})
# MSYS re-parses a Windows command line, so bash gets the check from the environment.
_CHECK_VAR = "DUMMYINDEX_CHECK"
_BASH_SCRIPT = f'eval "${_CHECK_VAR}"'
# Git Bash rewrites ``/api``-like arguments of native programs into Windows paths.
_NO_PATH_REWRITE = {"MSYS_NO_PATHCONV": "1", "MSYS2_ARG_CONV_EXCL": "*"}


@dataclass(frozen=True)
class CheckRun:
    command: str
    exit_code: int | None  # None: killed at the timeout
    output_sha256: str  # stdout and stderr, as one stream
    tail: str

    @property
    def passed(self) -> bool:
        return self.exit_code == 0

    def record(self) -> dict:
        return {
            "command": self.command,
            "exit_code": self.exit_code,
            "output_sha256": self.output_sha256,
            "timed_out": self.exit_code is None,
        }


def run_check(command: str, root: Path, timeout: float) -> CheckRun:
    """Run ``command`` in ``root``. A timeout kills the whole process tree."""
    args, shell = command_line(command, root, windows=os.name == "nt")
    env = None
    if args[1:] == ["-c", _BASH_SCRIPT]:
        env = {**os.environ, **_NO_PATH_REWRITE, _CHECK_VAR: command}
    # A file, not a pipe: a surviving grandchild must not block the wait.
    with tempfile.TemporaryFile() as output:
        try:
            proc = subprocess.Popen(
                args,
                shell=shell,
                cwd=root,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=subprocess.STDOUT,
                start_new_session=os.name != "nt",
            )
        except (OSError, ValueError) as exc:
            raise BuildLoopError(f"cannot start check {command!r}: {exc}") from exc
        job = ProcessJob.around(proc) if os.name == "nt" else None
        exit_code = None
        try:
            with contextlib.suppress(subprocess.TimeoutExpired):
                exit_code = proc.wait(timeout=timeout)
        finally:
            if exit_code is None:
                _kill_tree(proc, job)
            if job:
                job.close()
        digest, tail = _read_output(output)
    return CheckRun(command, exit_code, digest, tail)


def command_line(
    command: str, root: Path, *, windows: bool
) -> tuple[str | list[str], bool]:
    """``(args, shell)`` for ``Popen``."""
    if not windows:
        return command, True
    chars = list(_chars(command))
    if ("\\", None) in chars:  # Bash and shlex both swallow it
        raise BuildLoopError(
            f"check {command!r} has an unquoted backslash; "
            "use forward slashes in check commands"
        )
    needs_shell = any(
        (quote is None and char in _SHELL_OPERATORS)
        or (quote != "'" and char in _EXPANSIONS)
        for char, quote in chars
    )
    if not needs_shell:
        try:
            argv = shlex.split(command)
        except ValueError as exc:
            raise BuildLoopError(f"cannot parse check {command!r}: {exc}") from exc
        program = _resolve_program(argv[0], root) if argv else None
        if program:
            return [program, *argv[1:]], False
    bash = _find_bash()
    if bash:
        return [bash, "-c", _BASH_SCRIPT], False
    if needs_shell:
        raise BuildLoopError(
            f"check {command!r} needs a POSIX shell; "
            "install Git Bash or split it into single commands"
        )
    raise CheckFailedError(f"declared check failed: program not found: {command}")


def _resolve_program(program: str, root: Path) -> str | None:
    # Windows resolves a relative program against our cwd, not Popen's.
    if "/" in program or "\\" in program:
        return shutil.which(str(root / program))
    return shutil.which(program)


def _find_bash() -> str | None:
    """Git Bash first. A WSL launcher would run the check on another system."""
    git = shutil.which("git")
    # git.exe sits in ``Git/cmd`` or in ``Git/mingw64/bin``.
    homes = list(Path(git).parents)[1:3] if git else []
    candidates = [str(home / "bin" / "bash.exe") for home in homes]
    for candidate in [*candidates, shutil.which("bash")]:
        if candidate and os.path.isfile(candidate):
            if Path(candidate).parent.name.lower() not in _WSL_DIRS:
                return candidate
    return None


def _chars(command: str) -> Iterator[tuple[str, str | None]]:
    """``(char, open quote)`` by POSIX quoting; a bare escape yields its backslash."""
    quote = None
    rest = iter(command)
    for char in rest:
        if char == "\\" and quote != "'":
            escaped = next(rest, "")
            if quote is None:
                yield char, None
            elif escaped in _EXPANSIONS:  # sh drops this backslash, shlex keeps it
                yield escaped, quote
        elif char == quote:
            quote = None
        elif quote is None and char in "\"'":
            quote = char
        else:
            yield char, quote


def _kill_tree(proc: subprocess.Popen, job: ProcessJob | None) -> None:
    if os.name == "nt":
        if job:
            job.terminate()
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True
        )
    else:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
    proc.kill()
    proc.wait()


def _read_output(output: IO[bytes]) -> tuple[str, str]:
    digest = hashlib.sha256()
    output.seek(0)
    while chunk := output.read(65_536):
        digest.update(chunk)
    output.seek(max(0, output.tell() - _TAIL_BYTES))
    lines = output.read().decode("utf-8", errors="replace").splitlines()
    return digest.hexdigest(), "\n".join(lines[-_TAIL_LINES:])
