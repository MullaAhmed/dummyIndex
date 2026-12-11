"""`drift-ack` is a working exit for a feature with no basis (format-only changes)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.cli import dispatch


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(root), check=True, capture_output=True, text=True
    ).stdout


def _repo(root: Path) -> Path:
    """Feature ``auth`` owns two committed files; anchored at HEAD, no basis."""
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t.t")
    _git(root, "config", "user.name", "t")
    (root / "auth.py").write_bytes(b"def login(): return True\n")
    (root / "util.py").write_bytes(b"def helper(): return 1\n")
    ctx = root / ".context"
    fdir = ctx / "features" / "auth"
    fdir.mkdir(parents=True)
    (fdir / "feature.json").write_text(
        json.dumps(
            {"schema_version": 1, "feature_id": "auth", "files": ["auth.py", "util.py"]}
        ),
        encoding="utf-8",
    )
    (fdir / "spec.md").write_bytes(b"# auth\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    meta = {
        "schema_version": 1,
        "dummyindex_version": "0.28.0",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
        "root": str(root),
        "indexed_commit": _git(root, "rev-parse", "HEAD").strip(),
    }
    (ctx / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return ctx


def _reformat(root: Path, *rels: str) -> None:
    for rel in rels:
        (root / rel).write_bytes((root / rel).read_bytes() + b"\n")
    _git(root, "commit", "-qm", "format", *rels)


def _ack(root: Path, rel: str) -> int:
    return dispatch(
        ["drift-ack", str(root), "--feature", "auth", "--path", rel, "--reason", "fmt"]
    )


def _verify(root: Path) -> int:
    return dispatch(["reconcile-stamp", str(root), "--feature", "auth"])


def _drifted(root: Path, capsys: pytest.CaptureFixture[str]) -> tuple[list, list]:
    capsys.readouterr()
    assert dispatch(["reconcile", str(root), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert dispatch(["plan-update", str(root), "--json"]) == 0
    plan = json.loads(capsys.readouterr().out)
    return report["drifted_features"], plan["anchored"]["drifted_features"]


@pytest.mark.integration
def test_refusal_advice_ack_per_path_lets_verify_pass(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ctx = _repo(tmp_path)
    _reformat(tmp_path, "auth.py")
    assert _verify(tmp_path) == 1
    assert "drift-ack --feature auth --path <file>" in capsys.readouterr().err

    assert _ack(tmp_path, "auth.py") == 0

    assert _verify(tmp_path) == 0
    assert (ctx / "features" / "auth" / "basis.json").is_file()


@pytest.mark.integration
def test_fully_acked_feature_is_not_drifted_and_stamps(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _repo(tmp_path)
    _reformat(tmp_path, "auth.py", "util.py")
    assert _ack(tmp_path, "auth.py") == 0
    assert _ack(tmp_path, "util.py") == 0

    assert _drifted(tmp_path, capsys) == ([], [])
    assert dispatch(["reconcile-stamp", str(tmp_path)]) == 0


@pytest.mark.integration
def test_deleted_file_ack_clears_the_feature(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _repo(tmp_path)
    _git(tmp_path, "rm", "-q", "util.py")
    _git(tmp_path, "commit", "-qm", "rm util")
    assert _ack(tmp_path, "util.py") == 0

    assert _drifted(tmp_path, capsys) == ([], [])
    assert _verify(tmp_path) == 0


@pytest.mark.integration
def test_partial_ack_still_needs_a_doc_proof(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ctx = _repo(tmp_path)
    _reformat(tmp_path, "auth.py", "util.py")
    assert _ack(tmp_path, "auth.py") == 0

    assert _drifted(tmp_path, capsys) == (["auth"], ["auth"])
    assert _verify(tmp_path) == 1
    err = capsys.readouterr().err
    assert "util.py" in err
    assert "auth.py" not in err
    assert not (ctx / "features" / "auth" / "basis.json").exists()


@pytest.mark.integration
def test_ack_expires_on_the_next_edit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _repo(tmp_path)
    _reformat(tmp_path, "auth.py")
    assert _ack(tmp_path, "auth.py") == 0
    _reformat(tmp_path, "auth.py")

    assert _drifted(tmp_path, capsys) == (["auth"], ["auth"])
    assert dispatch(["reconcile-stamp", str(tmp_path)]) == 1


def _own_nested(root: Path) -> None:
    """Give ``auth`` a third file in a subfolder, then anchor at it."""
    ctx = root / ".context"
    (root / "src").mkdir()
    (root / "src" / "a.py").write_bytes(b"A = 1\n")
    feature = ctx / "features" / "auth" / "feature.json"
    data = json.loads(feature.read_text(encoding="utf-8"))
    data["files"].append("src/a.py")
    feature.write_text(json.dumps(data), encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "nested")
    meta = json.loads((ctx / "meta.json").read_text(encoding="utf-8"))
    meta["indexed_commit"] = _git(root, "rev-parse", "HEAD").strip()
    (ctx / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


@pytest.mark.integration
def test_ack_path_takes_backslashes(tmp_path: Path) -> None:
    ctx = _repo(tmp_path)
    _own_nested(tmp_path)
    _reformat(tmp_path, "src/a.py")

    assert _ack(tmp_path, ".\\src\\a.py") == 0

    acks = json.loads((ctx / "drift-acks.json").read_text(encoding="utf-8"))
    assert "src/a.py" in json.dumps(acks) and "\\" not in json.dumps(acks)
    assert _verify(tmp_path) == 0


@pytest.mark.integration
@pytest.mark.parametrize("rel", ["util.py", "auht.py", "other.py"])
def test_ack_path_without_drift_writes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], rel: str
) -> None:
    ctx = _repo(tmp_path)
    (tmp_path / "other.py").write_bytes(b"not owned\n")
    _reformat(tmp_path, "auth.py")

    assert _ack(tmp_path, rel) == 1

    err = capsys.readouterr().err
    assert "matches no drift" in err and "auth.py" in err
    assert not (ctx / "drift-acks.json").exists()


@pytest.mark.integration
def test_ack_path_on_a_clean_feature_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ctx = _repo(tmp_path)
    assert _ack(tmp_path, "auth.py") == 1
    assert "No file of feature 'auth' drifts now" in capsys.readouterr().err
    assert not (ctx / "drift-acks.json").exists()
