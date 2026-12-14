"""``build --check`` runs the declared command itself and records what happened."""

from __future__ import annotations

import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from dummyindex.context.cli.build_loop import run as run_build
from dummyindex.context.domains.buildloop import (
    BuildLoopError,
    check_runner,
    flip_item,
    parse_checklist,
    receipts,
)
from dummyindex.context.domains.buildloop.check_runner import (
    CheckRun,
    command_line,
    run_check,
)
from dummyindex.context.domains.buildloop.errors import CheckFailedError

_SLUG = "work"
_windows_only = pytest.mark.skipif(os.name != "nt", reason="Windows behavior")


def _py(code: str) -> str:
    return f'"{sys.executable}" -c "{code}"'


def _fwd(argument: str) -> str:
    """This Python with forward slashes, so a shell reads the path on every OS."""
    exe = sys.executable.replace("\\", "/")
    return f'"{exe}" {argument}'


def _bash(monkeypatch: pytest.MonkeyPatch, path: str | None) -> None:
    monkeypatch.setattr(check_runner, "_find_bash", lambda: path)


_PASS = _py("print('ok')")
_FAIL = _py("import sys; print('boom'); sys.exit(3)")


def _proposal(tmp_path: Path, *lines: str) -> Path:
    target = tmp_path / ".context" / "proposals" / _SLUG
    target.mkdir(parents=True)
    (target / "checklist.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (target / "proposal.json").write_text(
        json.dumps({"slug": _SLUG, "status": "planned"}), encoding="utf-8"
    )
    return target


def _item(command: str, *, extra: str = "") -> str:
    return f"- [ ] Build parser <!-- task:a --> <!-- check: {command} -->{extra}"


def _check(tmp_path: Path, *args: str) -> int:
    return run_build(
        ["--proposal", _SLUG, "--root", str(tmp_path), "--check", "a", *args]
    )


def _ticked(target: Path) -> bool:
    return parse_checklist(target / "checklist.md")[0].done


def _record(target: Path) -> dict:
    return json.loads((target / "checks.json").read_text(encoding="utf-8"))["a"]


def _forbid_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args):
        raise AssertionError("no command may run")

    monkeypatch.setattr(receipts, "run_check", refuse)


@pytest.mark.unit
def test_passing_check_ticks_and_records_measured_run(tmp_path):
    target = _proposal(tmp_path, _item(_PASS))
    assert _check(tmp_path) == 0
    assert _ticked(target)
    assert _record(target) == {
        "task_id": "a",
        "check": {
            "command": _PASS,
            "exit_code": 0,
            "output_sha256": hashlib.sha256(("ok" + os.linesep).encode()).hexdigest(),
            "timed_out": False,
        },
    }


@pytest.mark.unit
def test_failing_check_leaves_box_open_and_exits_one(tmp_path, capsys):
    target = _proposal(tmp_path, _item(_FAIL))
    assert _check(tmp_path) == 1
    assert not _ticked(target)
    assert _record(target)["check"]["exit_code"] == 3
    err = capsys.readouterr().err
    assert "exit_code 3" in err and "boom" in err
    status = json.loads((target / "proposal.json").read_text())["status"]
    assert status == "planned"


@pytest.mark.unit
def test_failure_prints_at_most_forty_output_lines(tmp_path, capsys):
    code = "import sys; [print('line', n) for n in range(100)]; sys.exit(1)"
    _proposal(tmp_path, _item(_py(code)))
    assert _check(tmp_path) == 1
    lines = capsys.readouterr().err.splitlines()
    assert "line 99" in lines and "line 59" not in lines
    assert sum(line.startswith("line ") for line in lines) == 40


@pytest.mark.unit
def test_timeout_kills_the_process_tree_and_is_recorded(tmp_path, capsys):
    # The grandchild inherits the output handle; a pipe-based wait would hang on it.
    code = (
        "import subprocess, sys; subprocess.run([sys.executable, '-c', "
        "'import time; time.sleep(60)'])"
    )
    target = _proposal(tmp_path, _item(_py(code)))
    started = time.monotonic()
    assert _check(tmp_path, "--check-timeout", "1") == 1
    assert time.monotonic() - started < 30
    assert not _ticked(target)
    record = _record(target)["check"]
    assert record["timed_out"] is True and record["exit_code"] is None
    assert "timed out" in capsys.readouterr().err


@pytest.mark.unit
def test_output_hash_is_stable(tmp_path):
    first, second = run_check(_PASS, tmp_path, 30), run_check(_PASS, tmp_path, 30)
    assert first.output_sha256 == second.output_sha256


@pytest.mark.unit
def test_check_runs_in_the_repo_root(tmp_path, monkeypatch):
    (tmp_path / "marker.txt").write_text("x", encoding="utf-8")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    code = "import os, sys; sys.exit(0 if os.path.exists('marker.txt') else 1)"
    _proposal(tmp_path, _item(_py(code)))
    assert _check(tmp_path) == 0


@pytest.mark.unit
def test_item_without_check_runs_nothing(tmp_path, monkeypatch):
    _forbid_runs(monkeypatch)
    target = _proposal(tmp_path, "- [ ] Build parser <!-- task:a -->")
    assert _check(tmp_path) == 0
    assert _ticked(target)
    assert not (target / "checks.json").exists()


@pytest.mark.unit
def test_deferred_item_without_check_runs_nothing(tmp_path, monkeypatch):
    _forbid_runs(monkeypatch)
    target = _proposal(
        tmp_path, "- [ ] Live <!-- task:a --> <!-- deferred: needs prod -->"
    )
    assert _check(tmp_path) == 0
    assert _ticked(target)
    assert "deferred" in (target / "checklist.md").read_text(encoding="utf-8")


_DEFERRED = " <!-- deferred: needs prod -->"


@pytest.mark.unit
def test_empty_check_marker_does_not_unpark(tmp_path, monkeypatch):
    _forbid_runs(monkeypatch)
    target = _proposal(tmp_path, _item("", extra=_DEFERRED))
    assert _check(tmp_path) == 0
    assert _DEFERRED in (target / "checklist.md").read_text(encoding="utf-8")


@pytest.mark.unit
def test_passing_check_unparks_a_deferred_item(tmp_path):
    target = _proposal(tmp_path, _item(_PASS, extra=_DEFERRED))
    assert _check(tmp_path) == 0
    assert (target / "checklist.md").read_text(encoding="utf-8") == (
        _item(_PASS).replace("[ ]", "[x]") + "\n"
    )
    assert _record(target)["check"]["exit_code"] == 0


@pytest.mark.unit
def test_unparking_keeps_a_text_derived_task_id(tmp_path):
    line = f"- [ ] Live <!-- check: {_PASS} -->{_DEFERRED}"
    target = _proposal(tmp_path, line)
    before = parse_checklist(target / "checklist.md")[0].item_id
    item = receipts.check_by_running(target / "checklist.md", before)
    assert item.done and item.defer_reason is None and "deferred" not in item.text
    assert parse_checklist(target / "checklist.md")[0] == item


@pytest.mark.unit
@pytest.mark.parametrize("exit_code", [3, None])
def test_failed_check_keeps_the_deferred_marker(tmp_path, monkeypatch, exit_code):
    target = _proposal(tmp_path, _item(_PASS, extra=_DEFERRED))
    before = (target / "checklist.md").read_bytes()
    monkeypatch.setattr(
        receipts, "run_check", lambda c, *_: CheckRun(c, exit_code, "0" * 64, "")
    )
    assert _check(tmp_path) == 1
    assert (target / "checklist.md").read_bytes() == before


@pytest.mark.unit
def test_receipt_cannot_tick_a_deferred_check_item(tmp_path, monkeypatch, capsys):
    _forbid_runs(monkeypatch)
    target = _proposal(tmp_path, _item(_PASS, extra=_DEFERRED))
    receipt = tmp_path / "receipt.json"
    receipt.write_text("{}", encoding="utf-8")
    assert _check(tmp_path, "--receipt", str(receipt)) == 2
    assert not _ticked(target)
    err = capsys.readouterr().err
    assert "bare --check" in err and "build check: running" not in err


@pytest.mark.unit
def test_ticked_item_does_not_run_again(tmp_path, monkeypatch):
    _forbid_runs(monkeypatch)
    _proposal(tmp_path, _item(_PASS).replace("[ ]", "[x]"))
    assert _check(tmp_path) == 0


@pytest.mark.unit
@pytest.mark.parametrize("value", ["0", "-1", "soon"])
def test_check_timeout_must_be_a_positive_integer(tmp_path, value):
    target = _proposal(tmp_path, _item(_PASS))
    assert _check(tmp_path, "--check-timeout", value) == 2
    assert not _ticked(target)


@pytest.mark.unit
def test_check_timeout_needs_check(tmp_path):
    _proposal(tmp_path, _item(_PASS))
    args = ["--proposal", _SLUG, "--root", str(tmp_path), "--status"]
    assert run_build([*args, "--check-timeout", "5"]) == 2


@pytest.mark.unit
def test_lock_is_free_while_the_check_runs(tmp_path, monkeypatch):
    target = _proposal(tmp_path, _item(_PASS), "- [ ] Other <!-- task:b -->")

    def tick_neighbour(command, _root, _timeout):
        flip_item(target / "checklist.md", "b")
        return CheckRun(command, 0, "0" * 64, "")

    monkeypatch.setattr(receipts, "run_check", tick_neighbour)
    assert _check(tmp_path) == 0
    assert all(it.done for it in parse_checklist(target / "checklist.md"))


@pytest.mark.unit
def test_command_edited_while_running_is_refused(tmp_path, monkeypatch):
    target = _proposal(tmp_path, _item(_PASS))

    def edit(command, _root, _timeout):
        (target / "checklist.md").write_text(_item("other") + "\n", encoding="utf-8")
        return CheckRun(command, 0, "0" * 64, "")

    monkeypatch.setattr(receipts, "run_check", edit)
    with pytest.raises(BuildLoopError, match="changed while"):
        receipts.check_by_running(target / "checklist.md", "a")
    assert not _ticked(target)


def _shim(root: Path) -> None:
    tools = root / "tools"
    tools.mkdir()
    if os.name == "nt":
        (tools / "ok.cmd").write_text("@exit /b 0\n", encoding="utf-8")
    (tools / "ok").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (tools / "ok").chmod(0o755)


@pytest.mark.unit
@pytest.mark.parametrize(
    "command",
    ["tools/ok", "tools/ok --flag a/b", "tools/ok && tools/ok", "tools/ok | tools/ok"],
)
def test_forward_slash_relative_program_runs(tmp_path, command):
    _shim(tmp_path)
    assert run_check(command, tmp_path, 30).exit_code == 0


@pytest.mark.unit
def test_shell_operators_keep_the_real_exit_code(tmp_path):
    command = f"{_PASS} && {_py('import sys; sys.exit(5)')}"
    assert run_check(command, tmp_path, 30).exit_code == 5


@pytest.mark.unit
def test_missing_program_fails_the_check(tmp_path):
    target = _proposal(tmp_path, _item("no-such-program-xyz --version"))
    assert _check(tmp_path) == 1
    assert not _ticked(target)


@pytest.mark.unit
def test_posix_commands_go_to_the_shell_unchanged(tmp_path):
    command = "tools/ok 'a b' && x"
    assert command_line(command, tmp_path, windows=False) == (command, True)


@pytest.mark.unit
@pytest.mark.parametrize(
    "command",
    [
        f"{_fwd(chr(45) + chr(99))} 'raise(SystemExit(1))' && {_fwd('-c pass')}",
        f"{_fwd('-c pass')} ; " + _fwd('-c "import sys; sys.exit(1)"'),
    ],
    ids=["single-quotes", "semicolon"],
)
def test_shell_syntax_cannot_false_pass(tmp_path, command):
    target = _proposal(tmp_path, _item(command))
    assert _check(tmp_path) == 1
    assert not _ticked(target)
    assert _record(target)["check"]["exit_code"] == 1


@pytest.mark.unit
def test_windows_single_quotes_need_no_shell(tmp_path, monkeypatch):
    _bash(monkeypatch, None)
    command = _fwd("-k 'a or b' '1 > 0' '$x'")
    args, shell = command_line(command, tmp_path, windows=True)
    assert not shell
    assert args[1:] == ["-k", "a or b", "1 > 0", "$x"]


@pytest.mark.unit
def test_windows_quoted_backslash_is_kept(tmp_path, monkeypatch):
    _bash(monkeypatch, None)
    command = f'"{sys.executable}" -c "print(\\"a|b\\")"'
    args, shell = command_line(command, tmp_path, windows=True)
    assert not shell
    assert args[1:] == ["-c", 'print("a|b")']


@pytest.mark.unit
@pytest.mark.parametrize(
    "command",
    [
        "a && b",
        "a ; b",
        "a || b",
        "a | b",
        "a & b",
        "a > o",
        "a < i",
        "(a)",
        'a "$(b)"',
        "a `b`",
        r'a "\$x"',
    ],
)
def test_windows_shell_syntax_goes_to_bash(tmp_path, monkeypatch, command):
    _bash(monkeypatch, "BASH")
    # Every program resolves, so only the syntax can pick bash.
    monkeypatch.setattr(check_runner, "_resolve_program", lambda *_: "PROGRAM")
    expected = (["BASH", "-c", check_runner._BASH_SCRIPT], False)
    assert command_line(command, tmp_path, windows=True) == expected


@pytest.mark.unit
def test_windows_unknown_program_goes_to_bash(tmp_path, monkeypatch):
    _bash(monkeypatch, "BASH")
    command = "no-such-program-xyz -x"
    expected = (["BASH", "-c", check_runner._BASH_SCRIPT], False)
    assert command_line(command, tmp_path, windows=True) == expected
    _bash(monkeypatch, None)
    with pytest.raises(CheckFailedError, match="program not found"):
        command_line(command, tmp_path, windows=True)


@pytest.mark.unit
@pytest.mark.parametrize("command", [r"tools\ok", r"python a\b.py && x"])
def test_windows_unquoted_backslash_is_refused(tmp_path, command):
    with pytest.raises(BuildLoopError, match="use forward slashes"):
        command_line(command, tmp_path, windows=True)


@pytest.mark.unit
@pytest.mark.parametrize(
    "command",
    [
        # No space: MSYS would re-parse an unquoted argument.
        "printf${IFS}'x;'>out",
        # MSYS eats backslashes before a single quote, even in a quoted argument.
        r"printf '%s;' 'y\\\\'>out",
    ],
    ids=["no-space", "backslashes"],
)
def test_bash_gets_the_command_verbatim(tmp_path, command):
    assert run_check(command, tmp_path, 30).exit_code == 0
    expected = "x;" if "x" in command else "y\\\\\\\\;"
    assert (tmp_path / "out").read_text(encoding="utf-8") == expected


@pytest.mark.unit
@pytest.mark.parametrize(("operator", "in_env"), [("", False), (" && echo", True)])
def test_only_bash_gets_the_check_in_the_environment(
    tmp_path, monkeypatch, operator, in_env
):
    monkeypatch.delenv(check_runner._CHECK_VAR, raising=False)
    seen = {}

    def popen(args, **kwargs):
        seen.update(kwargs)
        raise OSError("stop here")

    monkeypatch.setattr(check_runner.subprocess, "Popen", popen)
    with pytest.raises(BuildLoopError, match="cannot start"):
        run_check(_fwd("-V") + operator, tmp_path, 30)
    env = seen["env"] or {}
    assert (check_runner._CHECK_VAR in env) is (in_env and os.name == "nt")


@pytest.mark.unit
@_windows_only
def test_without_bash_a_shell_check_exits_two(tmp_path, monkeypatch, capsys):
    _bash(monkeypatch, None)
    target = _proposal(tmp_path, _item(f"{_PASS} && {_PASS}"))
    assert _check(tmp_path) == 2
    assert not _ticked(target)
    assert not (target / "checks.json").exists()
    assert "install Git Bash" in capsys.readouterr().err


@pytest.mark.unit
@_windows_only
def test_without_bash_a_missing_program_exits_one(tmp_path, monkeypatch, capsys):
    _bash(monkeypatch, None)
    target = _proposal(tmp_path, _item("no-such-program-xyz --version"))
    assert _check(tmp_path) == 1
    assert not _ticked(target)
    assert "program not found" in capsys.readouterr().err


@pytest.mark.unit
@_windows_only
def test_timeout_kills_the_process_tree_under_bash(tmp_path):
    (tmp_path / "child.py").write_text(
        "import os, time\nopen('pid', 'w').write(str(os.getpid()))\ntime.sleep(60)\n",
        encoding="utf-8",
    )
    run = run_check(f"{_fwd('child.py')} && echo done", tmp_path, 5)
    assert run.exit_code is None
    pid = (tmp_path / "pid").read_text(encoding="utf-8")
    listing = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True
    ).stdout
    assert pid not in listing


@pytest.mark.unit
@pytest.mark.parametrize("folder", ["System32", "WindowsApps"])
def test_find_bash_skips_the_wsl_launchers(tmp_path, monkeypatch, folder):
    launcher = tmp_path / folder / "bash.exe"
    launcher.parent.mkdir()
    launcher.touch()
    monkeypatch.setattr(
        check_runner.shutil,
        "which",
        lambda name: str(launcher) if name == "bash" else None,
    )
    assert check_runner._find_bash() is None


@pytest.mark.unit
@pytest.mark.parametrize("git", ["cmd/git.exe", "mingw64/bin/git.exe"])
def test_find_bash_prefers_the_one_beside_git(tmp_path, monkeypatch, git):
    bash = tmp_path / "Git" / "bin" / "bash.exe"
    bash.parent.mkdir(parents=True)
    bash.touch()
    found = {"git": str(tmp_path / "Git" / git), "bash": "elsewhere"}
    monkeypatch.setattr(check_runner.shutil, "which", found.get)
    assert check_runner._find_bash() == str(bash)


@pytest.mark.unit
def test_bash_passes_slash_arguments_to_programs_unchanged(tmp_path, monkeypatch):
    for name in ("MSYS_NO_PATHCONV", "MSYS2_ARG_CONV_EXCL"):
        monkeypatch.delenv(name, raising=False)
    echo = _fwd('-c "import sys; print(sys.argv[1])"')
    run = run_check(f"{echo} /api && {_fwd('-c pass')} > /dev/null", tmp_path, 30)
    assert (run.exit_code, run.tail) == (0, "/api")


_SLEEP = '-c "import time; time.sleep(60)"'


def _alive(pid: int) -> bool:
    if os.name == "nt":  # os.kill(pid, 0) terminates the process on Windows
        listing = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True
        ).stdout
        return str(pid) in listing.split()
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def _gone(pid: int) -> bool:
    deadline = time.monotonic() + 5  # termination is asynchronous
    while _alive(pid):
        if time.monotonic() > deadline:
            return False
        time.sleep(0.1)
    return True


@pytest.fixture
def orphaner(tmp_path):
    """``middle.py`` starts a sleeper, records its pid and exits."""
    (tmp_path / "middle.py").write_text(
        "import subprocess, sys\n"
        "code = 'import time; time.sleep(60)'\n"
        "child = subprocess.Popen([sys.executable, '-c', code])\n"
        "open('pid', 'w').write(str(child.pid))\n",
        encoding="utf-8",
    )
    (tmp_path / "top.py").write_text(
        "import subprocess, sys, time\n"
        "subprocess.run([sys.executable, 'middle.py'])\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )
    yield lambda: int((tmp_path / "pid").read_text(encoding="utf-8"))
    if (tmp_path / "pid").exists():
        pid = int((tmp_path / "pid").read_text(encoding="utf-8"))
        if _alive(pid):
            os.kill(pid, signal.SIGTERM)


@pytest.mark.unit
@pytest.mark.parametrize(
    "command",
    [_fwd("top.py"), f"{_fwd('middle.py')} && {_fwd(_SLEEP)}"],
    ids=["direct", "shell-chain"],
)
def test_timeout_kills_an_orphaned_grandchild(tmp_path, orphaner, command):
    assert run_check(command, tmp_path, 3).exit_code is None
    assert _gone(orphaner())


@pytest.mark.unit
def test_finished_check_leaves_its_background_process_alone(tmp_path, orphaner):
    assert run_check(_fwd("middle.py"), tmp_path, 30).exit_code == 0
    assert _alive(orphaner())


@pytest.mark.unit
@_windows_only
def test_timeout_without_a_job_object_still_kills_the_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(check_runner.ProcessJob, "around", lambda _proc: None)
    (tmp_path / "child.py").write_text(
        "import os, time\nopen('pid', 'w').write(str(os.getpid()))\ntime.sleep(60)\n",
        encoding="utf-8",
    )
    assert run_check(f"{_fwd('child.py')} && echo done", tmp_path, 5).exit_code is None
    assert _gone(int((tmp_path / "pid").read_text(encoding="utf-8")))
