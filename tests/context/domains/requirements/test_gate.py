"""Warn-only gate: the prompt always passes; unmet rows warn, bypass mutes."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from dummyindex.context.domains.requirements import (
    PluginRequirement,
    RequirementKind,
    RequirementRow,
    Requirements,
    RequirementStatus,
    gate_decision,
    read_bypass,
    run_gate,
    write_bypass,
    write_ok_marker,
    write_requirements,
)
from dummyindex.context.domains.requirements import gate as gate_mod
from dummyindex.context.domains.requirements.check import CLI_FIX
from dummyindex.context.domains.requirements.constants import (
    BYPASS_ENV,
    BYPASS_REL,
    CONFIG_TOML_REL,
    OK_MARKER_REL,
)

PLUGIN = "superpowers@claude-plugins-official"
NOW = datetime(2026, 11, 13, 12, 0, tzinfo=timezone.utc)
_S = RequirementStatus


def _row(status: RequirementStatus, name: str = "x", reason: str = "", fix: str = ""):
    return RequirementRow(
        kind=RequirementKind.PLUGIN, name=name, status=status, reason=reason, fix=fix
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / ".context").mkdir(parents=True)
    return root


@pytest.fixture
def config_dir(tmp_path: Path) -> Path:
    path = tmp_path / "claude-config"
    path.mkdir()
    return path


def _config(project: Path, plugins: tuple[PluginRequirement, ...] = ()) -> None:
    write_requirements(project / CONFIG_TOML_REL, Requirements(plugins=plugins))


def _run(project: Path, config_dir: Path, stdin: str, env=None) -> str:
    return run_gate(
        project,
        stdin,
        claude_config_dir=config_dir,
        family_stamp="0.39.0",
        cli_version="0.39.0",
        env=env or {},
        now=NOW,
    )


def _prompt(text: str) -> str:
    return json.dumps({"prompt": text})


def _unmet_project(project: Path, config_dir: Path) -> None:
    # Plugin not enabled anywhere: a proven missing row.
    _config(project, (PluginRequirement(id=PLUGIN),))


@pytest.mark.unit
def test_unmet_warns_with_fix_and_mute_hint_never_blocks(project, config_dir):
    _unmet_project(project, config_dir)
    out = json.loads(_run(project, config_dir, _prompt("implement the thing")))
    assert "decision" not in out
    text = out["hookSpecificOutput"]["additionalContext"]
    assert out["systemMessage"] == text
    assert PLUGIN in text
    assert f"/plugin install {PLUGIN}" in text
    assert "dummyindex context requirements sync" in text
    assert CLI_FIX in text
    assert "dummyindex context requirements bypass --hours N" in text
    assert BYPASS_ENV in text


@pytest.mark.unit
def test_version_mismatch_warns_with_cli_fix_never_blocks(
    project, config_dir, monkeypatch
):
    _config(project)
    row = _row(_S.VERSION_MISMATCH, "dummyindex-cli", "need >=9", CLI_FIX)
    monkeypatch.setattr(gate_mod, "check_requirements", lambda *a, **k: (row,))
    out = json.loads(_run(project, config_dir, _prompt("hello")))
    assert "decision" not in out
    text = out["systemMessage"]
    assert "dummyindex-cli" in text and "need >=9" in text
    assert text.count(CLI_FIX) == 2  # the row's fix and the outdated-CLI line


@pytest.mark.unit
def test_met_prints_nothing_and_writes_ok_marker(project, config_dir):
    _config(project)
    assert _run(project, config_dir, _prompt("hello")) == ""
    assert (project / OK_MARKER_REL).is_file()


@pytest.mark.unit
def test_no_config_prints_nothing(project, config_dir):
    assert _run(project, config_dir, _prompt("hello")) == ""
    assert not (project / OK_MARKER_REL).exists()


@pytest.mark.unit
@pytest.mark.parametrize(
    "prompt",
    [
        "/dummyindex-update",
        f"/plugin install {PLUGIN}",
        "/clear",
        "  /exit",
        "/dummyindex",
    ],
)
def test_exempt_prompts_pass_without_output(project, config_dir, prompt):
    _unmet_project(project, config_dir)
    assert _run(project, config_dir, _prompt(prompt)) == ""


@pytest.mark.unit
def test_malformed_stdin_warns_like_a_normal_prompt(project, config_dir):
    _unmet_project(project, config_dir)
    out = json.loads(_run(project, config_dir, "not json at all"))
    assert "decision" not in out
    assert PLUGIN in out["systemMessage"]


@pytest.mark.unit
def test_internal_error_passes_with_warning(project, config_dir, monkeypatch):
    _unmet_project(project, config_dir)

    def boom(*_args, **_kwargs):
        raise RuntimeError("registry exploded")

    monkeypatch.setattr(gate_mod, "check_requirements", boom)
    out = json.loads(_run(project, config_dir, _prompt("hello")))
    assert "decision" not in out
    text = out["hookSpecificOutput"]["additionalContext"]
    assert "gate error" in text and "registry exploded" in text


@pytest.mark.unit
def test_unknown_row_passes_silently(project, config_dir):
    # `requirements check` exits 0 on unknown; a dev build must not warn every prompt.
    _config(project, (PluginRequirement(id=PLUGIN),))
    _enable = config_dir / "settings.json"
    _enable.write_text(json.dumps({"enabledPlugins": {PLUGIN: True}}), encoding="utf-8")
    registry = config_dir / "plugins" / "installed_plugins.json"
    registry.parent.mkdir(parents=True)
    registry.write_text("{broken", encoding="utf-8")
    assert _run(project, config_dir, _prompt("hello")) == ""
    assert not (project / OK_MARKER_REL).exists()


@pytest.mark.unit
def test_invalid_config_passes_with_warning(project, config_dir):
    (project / CONFIG_TOML_REL).write_text("schema_version = 2\n", encoding="utf-8")
    out = json.loads(_run(project, config_dir, _prompt("hello")))
    assert "decision" not in out
    assert "config.toml invalid" in out["hookSpecificOutput"]["additionalContext"]


@pytest.mark.unit
def test_valid_bypass_file_mutes_warning(project, config_dir):
    _unmet_project(project, config_dir)
    write_bypass(project, 2, now=NOW)
    assert _run(project, config_dir, _prompt("hello")) == ""


@pytest.mark.unit
def test_bypass_env_var_mutes_warning(project, config_dir):
    _unmet_project(project, config_dir)
    assert _run(project, config_dir, _prompt("hello"), env={BYPASS_ENV: "1"}) == ""


@pytest.mark.unit
def test_expired_bypass_file_is_ignored(project, config_dir):
    _unmet_project(project, config_dir)
    write_bypass(project, 1, now=NOW - timedelta(hours=5))
    out = json.loads(_run(project, config_dir, _prompt("hello")))
    assert PLUGIN in out["systemMessage"]


@pytest.mark.unit
def test_bypass_env_other_than_one_is_ignored(project, config_dir):
    _unmet_project(project, config_dir)
    out = json.loads(_run(project, config_dir, _prompt("hello"), env={BYPASS_ENV: "0"}))
    assert PLUGIN in out["systemMessage"]


@pytest.mark.unit
@pytest.mark.parametrize("status", [_S.MISSING, _S.VERSION_MISMATCH])
def test_gate_decision_warns_on_every_unmet_status(status):
    rows = (_row(status, "a", fix="do-a"), _row(_S.SATISFIED, "b"))
    warning = gate_decision(rows, prompt="hi", bypass=False).warning
    assert warning and "a is " + status.value in warning and "Fix: do-a" in warning
    assert "b is" not in warning


@pytest.mark.unit
@pytest.mark.parametrize("status", [_S.UNKNOWN, _S.INVALID])
def test_gate_decision_ignores_rows_that_prove_no_gap(status):
    rows = (_row(status, "a"), _row(_S.SATISFIED, "b"))
    assert gate_decision(rows, prompt="hi", bypass=False).warning is None


@pytest.mark.unit
def test_gate_decision_satisfied_rows_have_no_warning():
    rows = (_row(_S.SATISFIED, "a"),)
    assert gate_decision(rows, prompt="hi", bypass=False).warning is None


@pytest.mark.unit
def test_gate_decision_bypass_or_exempt_prompt_has_no_warning_when_unmet():
    rows = (_row(_S.MISSING, "a"),)
    assert gate_decision(rows, prompt="hi", bypass=True).warning is None
    assert (
        gate_decision(rows, prompt="  /plugin install x", bypass=False).warning is None
    )


@pytest.mark.unit
def test_read_bypass_bad_file_is_false(project):
    path = project / BYPASS_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    assert read_bypass(project, env={}, now=NOW) is False


@pytest.mark.unit
def test_read_bypass_naive_expiry_is_false(project):
    path = project / BYPASS_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"expires": "2099-01-01T00:00:00"}), encoding="utf-8")
    assert read_bypass(project, env={}, now=NOW) is False


@pytest.mark.unit
def test_read_bypass_env_one_is_true(project):
    assert read_bypass(project, env={BYPASS_ENV: "1"}, now=NOW) is True


@pytest.mark.unit
@pytest.mark.parametrize("hours", [1, 24])
def test_write_bypass_accepts_bounds(project, hours):
    path = write_bypass(project, hours, now=NOW)
    assert path == project / BYPASS_REL
    assert read_bypass(project, env={}, now=NOW) is True


@pytest.mark.unit
@pytest.mark.parametrize("hours", [0, 25, -1, True])
def test_write_bypass_rejects_out_of_range(project, hours):
    with pytest.raises(ValueError):
        write_bypass(project, hours, now=NOW)


@pytest.mark.unit
def test_write_ok_marker_records_the_cli_version(project):
    write_ok_marker(project, "0.39.0")
    assert (project / OK_MARKER_REL).read_text(encoding="utf-8") == "ok 0.39.0\n"


@pytest.mark.unit
def test_met_gate_marks_ok_for_the_running_cli_version(project, config_dir):
    _config(project)
    assert _run(project, config_dir, _prompt("hello")) == ""
    assert (project / OK_MARKER_REL).read_text(encoding="utf-8") == "ok 0.39.0\n"


@pytest.mark.unit
def test_ok_marker_write_failure_is_silent(project, config_dir, monkeypatch):
    _config(project)

    def read_only(_project_root, _cli_version):
        raise PermissionError("cache is read-only")

    monkeypatch.setattr(gate_mod, "write_ok_marker", read_only)
    assert _run(project, config_dir, _prompt("hello")) == ""
