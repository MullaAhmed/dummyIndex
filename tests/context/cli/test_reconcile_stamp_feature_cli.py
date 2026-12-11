"""CLI: `reconcile-stamp --feature` verifies one feature; the bare stamp refuses on drift."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from dummyindex.context.build import reconcile
from dummyindex.context.cli import dispatch


def _git(path: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(path), check=True, capture_output=True, text=True
    ).stdout


def _repo(tmp_path: Path) -> tuple[Path, str]:
    """Committed ``auth.py`` and ``db.py``; features ``auth`` and ``db``; anchored at HEAD."""
    root = tmp_path
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@t.t")
    _git(root, "config", "user.name", "t")
    (root / "auth.py").write_bytes(b"def login(): return True\n")
    (root / "db.py").write_bytes(b"def conn(): return 1\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    head = _git(root, "rev-parse", "HEAD").strip()
    ctx = root / ".context"
    for fid, src in (("auth", "auth.py"), ("db", "db.py")):
        fdir = ctx / "features" / fid
        fdir.mkdir(parents=True)
        (fdir / "feature.json").write_text(
            json.dumps({"schema_version": 1, "feature_id": fid, "files": [src]}),
            encoding="utf-8",
        )
        (fdir / "spec.md").write_text(f"# {fid}\n", encoding="utf-8")
    meta = {
        "schema_version": 1,
        "dummyindex_version": "0.28.0",
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
        "root": str(root),
        "indexed_commit": head,
    }
    (ctx / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return root, head


@pytest.mark.unit
def test_feature_with_force_is_usage_error(tmp_path: Path) -> None:
    root, _ = _repo(tmp_path)
    assert dispatch(["reconcile-stamp", str(root), "--feature", "auth", "--force"]) == 2


@pytest.mark.unit
def test_verify_drifted_feature_exits_zero_and_writes_basis(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _repo(tmp_path)
    (root / "auth.py").write_bytes(b"def login(): return False\n")

    assert dispatch(["reconcile-stamp", str(root), "--feature", "auth"]) == 0
    assert "verified" in capsys.readouterr().out
    assert (root / ".context" / "features" / "auth" / "basis.json").is_file()


@pytest.mark.unit
def test_unknown_feature_exits_two(tmp_path: Path) -> None:
    root, _ = _repo(tmp_path)
    assert dispatch(["reconcile-stamp", str(root), "--feature", "nope"]) == 2


@pytest.mark.unit
@pytest.mark.parametrize(
    ("body", "why"),
    [
        (b"{broken", "JSONDecodeError"),
        (b"\xff\xfe{}", "UnicodeDecodeError"),
        (b"[]", "not a JSON object"),
        (b'{"files": "auth.py"}', '"files" is not a list'),
    ],
)
def test_unreadable_record_is_not_reported_as_unknown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], body: bytes, why: str
) -> None:
    root, _ = _repo(tmp_path)
    fdir = root / ".context" / "features" / "auth"
    (fdir / "feature.json").write_bytes(body)

    assert dispatch(["reconcile-stamp", str(root), "--feature", "auth"]) == 2

    err = capsys.readouterr().err
    assert "unreadable" in err and why in err and "unknown feature" not in err
    assert not (fdir / "basis.json").exists()


@pytest.mark.unit
def test_docs_unchanged_refusal_names_drift_ack(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _repo(tmp_path)
    assert dispatch(["reconcile-stamp", str(root), "--feature", "auth"]) == 0
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    capsys.readouterr()

    assert dispatch(["reconcile-stamp", str(root), "--feature", "auth"]) == 1
    assert "drift-ack" in capsys.readouterr().err


@pytest.mark.unit
def test_bare_stamp_with_drifted_feature_names_feature_verb(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _repo(tmp_path)
    (root / "auth.py").write_bytes(b"def login(): return False\n")
    capsys.readouterr()

    assert dispatch(["reconcile-stamp", str(root)]) == 1
    assert "reconcile-stamp --feature" in capsys.readouterr().err


@pytest.mark.unit
def test_manifest_write_failure_exit_one_and_anchor_held(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, _ = _repo(tmp_path)
    _git(root, "commit", "-q", "--allow-empty", "-m", "noop")
    assert dispatch(["reconcile-stamp", str(root), "--feature", "auth"]) == 0
    assert dispatch(["reconcile-stamp", str(root), "--feature", "db"]) == 0

    def _fail(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(reconcile, "write_manifest", _fail)
    capsys.readouterr()
    assert dispatch(["reconcile-stamp", str(root)]) == 1
    assert "the anchor did not move" in capsys.readouterr().err


@pytest.mark.unit
def test_reconcile_json_has_unreadable_records_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = _repo(tmp_path)
    capsys.readouterr()
    assert dispatch(["reconcile", str(root), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["unreadable_feature_records"] == []


@pytest.mark.unit
def test_maintain_stamp_rejects_force(tmp_path: Path) -> None:
    root, _ = _repo(tmp_path)
    assert (
        dispatch(["maintain", "stamp", "--feature", "auth", "--force", "--root", str(root)])
        == 2
    )
