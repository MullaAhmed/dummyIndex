"""A receipt never speaks for a declared ``<!-- check: -->``: the CLI runs it."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

from dummyindex.context.domains.buildloop import BuildLoopError, parse_checklist
from dummyindex.context.domains.buildloop.receipts import check_with_receipt

CHECK = f'"{sys.executable}" -c "import sys; sys.exit(0)"'
FAILING = f'"{sys.executable}" -c "import sys; sys.exit(1)"'


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        "dummyindex.context.domains.buildloop.receipts.head_commit",
        lambda _root: "revision",
    )
    checklist = tmp_path / ".context/proposals/work/checklist.md"
    checklist.parent.mkdir(parents=True)
    checklist.write_text(
        f"- [ ] Build parser <!-- check: {CHECK} -->\n", encoding="utf-8"
    )
    artifact = tmp_path / "parser.py"
    artifact.write_text("correct\n", encoding="utf-8")
    return tmp_path, checklist, artifact


def _receipt(item_id: str, text: str, artifact: Path, **overrides) -> dict:
    base = {
        "task_id": item_id,
        "task_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "source_commit": "revision",
        "state": "implemented",
        "artifacts": [
            {
                "path": "parser.py",
                "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
            }
        ],
    }
    base.update(overrides)
    return base


def _write_receipt(root: Path, receipt: dict) -> Path:
    path = root / "receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    return path


def _submit(root: Path, checklist: Path, artifact: Path, **overrides):
    item = parse_checklist(checklist)[0]
    receipt = _receipt(item.item_id, item.text, artifact, **overrides)
    return check_with_receipt(checklist, item.item_id, _write_receipt(root, receipt))


def _stored(checklist: Path) -> dict:
    item = parse_checklist(checklist)[0]
    return json.loads((checklist.parent / "checks.json").read_text())[item.item_id]


@pytest.mark.unit
@pytest.mark.parametrize(
    "claim",
    [{}, {"check": {"command": "other", "exit_code": 1}}, {"check": "forged"}],
)
def test_receipt_claim_is_replaced_by_the_measured_run(workspace, claim):
    root, checklist, artifact = workspace
    assert _submit(root, checklist, artifact, **claim).done
    assert _stored(checklist)["check"]["command"] == CHECK
    assert _stored(checklist)["check"]["exit_code"] == 0
    assert len(_stored(checklist)["check"]["output_sha256"]) == 64


@pytest.mark.unit
def test_claimed_success_cannot_tick_a_failing_check(workspace):
    root, checklist, artifact = workspace
    checklist.write_text(
        f"- [ ] Build parser <!-- check: {FAILING} -->\n", encoding="utf-8"
    )
    with pytest.raises(BuildLoopError, match="failed with exit_code 1"):
        _submit(root, checklist, artifact, check={"command": FAILING, "exit_code": 0})
    assert not parse_checklist(checklist)[0].done


@pytest.mark.unit
def test_invalid_receipt_is_refused_before_the_check_runs(workspace, monkeypatch):
    root, checklist, artifact = workspace

    def refuse(*_args):
        raise AssertionError("no command may run")

    monkeypatch.setattr(
        "dummyindex.context.domains.buildloop.receipts.run_check", refuse
    )
    with pytest.raises(BuildLoopError, match="stale"):
        _submit(root, checklist, artifact, source_commit="old")


@pytest.mark.unit
def test_artifact_changed_by_the_check_is_refused(workspace):
    root, checklist, artifact = workspace
    command = f"\"{sys.executable}\" -c \"open('parser.py', 'w').write('x')\""
    checklist.write_text(
        f"- [ ] Build parser <!-- check: {command} -->\n", encoding="utf-8"
    )
    with pytest.raises(BuildLoopError, match="changed"):
        _submit(root, checklist, artifact)
    assert not parse_checklist(checklist)[0].done


@pytest.mark.unit
@pytest.mark.parametrize("exit_code", ["0", True, 1])
def test_free_form_check_block_is_still_validated(workspace, exit_code):
    root, checklist, artifact = workspace
    checklist.write_text("- [ ] Build parser\n", encoding="utf-8")
    with pytest.raises(BuildLoopError, match="check"):
        _submit(
            root, checklist, artifact, check={"command": "x", "exit_code": exit_code}
        )


@pytest.mark.unit
def test_legacy_item_still_ticks_without_check(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "dummyindex.context.domains.buildloop.receipts.head_commit",
        lambda _root: "revision",
    )
    checklist = tmp_path / ".context/proposals/work/checklist.md"
    checklist.parent.mkdir(parents=True)
    checklist.write_text("- [ ] Build parser\n", encoding="utf-8")
    artifact = tmp_path / "parser.py"
    artifact.write_text("correct\n", encoding="utf-8")
    item = parse_checklist(checklist)[0]
    receipt = _receipt(item.item_id, item.text, artifact)
    assert check_with_receipt(
        checklist, item.item_id, _write_receipt(tmp_path, receipt)
    ).done
