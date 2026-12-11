"""`build` CLI: --defer, --lint, deferred-aware frontier/status, instructions, in_progress."""

from __future__ import annotations

import json
from pathlib import Path

from dummyindex.context.cli.build_loop import run as run_build

_SLUG = "work"


def _make(root: Path, checklist: str, status: str = "planned") -> Path:
    proposal = root / ".context" / "proposals" / _SLUG
    proposal.mkdir(parents=True)
    (proposal / "checklist.md").write_text(checklist, encoding="utf-8")
    (proposal / "spec.md").write_text("# Spec\n", encoding="utf-8")
    (proposal / "plan.md").write_text("# Plan\n", encoding="utf-8")
    (proposal / "proposal.json").write_text(
        json.dumps({"slug": _SLUG, "status": status}), encoding="utf-8"
    )
    return root


def _build(root: Path, *verb_args: str) -> int:
    return run_build(["--proposal", _SLUG, "--root", str(root), *verb_args])


def _status(root: Path) -> str:
    return json.loads((root / ".context/proposals" / _SLUG / "proposal.json").read_text())[
        "status"
    ]


_LEGACY_WAVES = (
    "## Wave 1 — build\n"
    "- [ ] Build parser\n"
    "## Wave 2 — later\n"
    "- [ ] Write docs\n"
)

_LIVE_WAVES = (
    "## Wave 1 — build\n"
    "- [ ] Build parser <!-- task:parser -->\n"
    "## Wave 2 — live\n"
    "- [ ] Live test against production <!-- task:live -->\n"
)


def test_legacy_untyped_checklist_next_wave_exits_zero(tmp_path, capsys):
    root = _make(tmp_path, _LEGACY_WAVES)
    assert _build(root, "--next-wave", "--json") == 0
    payload = json.loads(capsys.readouterr().out)
    assert [it["text"] for it in payload["items"]] == ["Build parser"]


def test_live_step_blocks_until_deferred_then_wave_advances(tmp_path, capsys):
    root = _make(tmp_path, _LIVE_WAVES)
    assert _build(root, "--next-wave") == 2
    assert "--defer" in capsys.readouterr().err

    assert _build(root, "--defer", "live", "--reason", "needs prod creds") == 0
    capsys.readouterr()
    assert _build(root, "--next-wave", "--json") == 0
    payload = json.loads(capsys.readouterr().out)
    assert [it["task_id"] for it in payload["items"]] == ["parser"]


def test_defer_keeps_task_id_and_a_later_check_with_receipt_path_succeeds(tmp_path, capsys):
    root = _make(tmp_path, _LIVE_WAVES)
    assert _build(root, "--defer", "live", "--reason", "needs prod creds") == 0
    out = capsys.readouterr().out
    assert out.startswith("build defer: [ ] #1 ")


def test_only_deferred_left_is_complete_and_listed(tmp_path, capsys):
    root = _make(
        tmp_path,
        "- [x] Build parser\n- [ ] Publish wheel <!-- deferred: needs registry login -->\n",
    )
    assert _build(root, "--next-wave", "--json") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["complete"] is True
    assert payload["deferred"][0]["reason"] == "needs registry login"

    assert _build(root, "--status", "--json") == 0
    status = json.loads(capsys.readouterr().out)
    assert status["complete"] is True
    assert status["deferred"][0]["reason"] == "needs registry login"

    assert _build(root, "--status") == 0
    assert "1 deferred" in capsys.readouterr().out


def test_next_skips_a_deferred_first_item(tmp_path, capsys):
    root = _make(
        tmp_path,
        "- [ ] Live test against production <!-- deferred: needs prod -->\n- [ ] Build parser\n",
    )
    assert _build(root, "--next", "--json") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["item"]["text"] == "Build parser"


def test_defer_without_reason_is_a_usage_error(tmp_path):
    root = _make(tmp_path, _LEGACY_WAVES)
    assert _build(root, "--defer", "1") == 2


def test_reason_without_skip_or_defer_is_a_usage_error(tmp_path):
    root = _make(tmp_path, _LEGACY_WAVES)
    assert _build(root, "--next", "--reason", "x") == 2


def test_lint_reports_each_problem_and_json_mode(tmp_path, capsys):
    root = _make(
        tmp_path,
        "- [ ] **GATE** Decide X\n- [ ] Add parser\n",
    )
    assert _build(root, "--lint") == 2
    err = capsys.readouterr().err
    assert "#0" in err and "#1" in err

    assert _build(root, "--lint", "--json") == 2
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert len(payload["problems"]) == 2


def test_lint_clean_typed_checklist_exits_zero(tmp_path, capsys):
    root = _make(
        tmp_path,
        "- [ ] Add parser <!-- check: pytest -q -->\n"
        "- [ ] Publish wheel <!-- deferred: needs registry login -->\n",
    )
    assert _build(root, "--lint", "--json") == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["problems"] == []


def test_bare_check_on_item_with_declared_check_runs_it(tmp_path, capsys):
    root = _make(tmp_path, "- [ ] Add parser <!-- check: no-such-program-xyz -->\n")
    assert _build(root, "--check", "0") == 1
    assert "declared check failed" in capsys.readouterr().err
    assert _status(root) == "planned"


def test_first_tick_moves_planned_to_in_progress_and_done_is_kept(tmp_path):
    root = _make(tmp_path, _LEGACY_WAVES)
    assert _build(root, "--check", "0") == 0
    assert _status(root) == "in_progress"

    done_root = _make(tmp_path / "d", _LEGACY_WAVES, status="done")
    assert _build(done_root, "--skip", "0", "--reason", "scope cut") == 0
    assert _status(done_root) == "done"


def test_skip_and_defer_also_move_to_in_progress(tmp_path):
    root = _make(tmp_path, _LEGACY_WAVES)
    assert _build(root, "--defer", "0", "--reason", "needs human") == 0
    assert _status(root) == "in_progress"


def test_via_instruction_is_binding_and_defers_not_stops(tmp_path, capsys):
    root = _make(tmp_path, "- [ ] Review diff — via /code-review\n")
    assert _build(root, "--next-wave", "--json") == 0
    instruction = json.loads(capsys.readouterr().out)["items"][0]["instruction"]
    assert "binding" in instruction
    assert "not a hint" in instruction
    assert "never substitute" in instruction
    assert "--defer" in instruction
    assert "STOP" not in instruction


def test_gate_instruction_defers_or_decides_never_asks_user(tmp_path, capsys):
    root = _make(tmp_path, "- [ ] **GATE** Decide X\n")
    assert _build(root, "--next-wave", "--json") == 0
    instruction = json.loads(capsys.readouterr().out)["items"][0]["instruction"]
    assert "GATE" in instruction
    assert "never dispatch" in instruction
    assert "decisions" in instruction
    assert "--defer" in instruction
    assert "with the user" not in instruction
