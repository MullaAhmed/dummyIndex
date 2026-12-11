# commit-diff → feature-ownership drift report (read-only); stamp_reconciled is the one write
"""Reconcile report: detect drift between the indexed commit and HEAD.

:func:`compute_reconcile_report` diffs ``meta.indexed_commit`` against HEAD and the
working tree, mapping each changed path to the features that list it. It never writes
or decides taxonomy (the council places files); with no anchor or git it reports only
pending markers. :func:`stamp_reconciled` advances the anchor and refuses while drift or
un-reconciled work remains. :func:`verify_feature` records one feature's basis, the only
per-feature write. Both hold ``context_write_lock``.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from fnmatch import fnmatch
from pathlib import Path

from dummyindex.context.build.common import collect_doc_paths
from dummyindex.context.build.doc_basis import (
    CORE_DOC_NAMES,
    FeatureBasis,
    basis_sha,
    blob_sha,
    drifted_paths,
    read_basis,
    snapshot_docs,
    snapshot_files,
    write_basis,
)
from dummyindex.context.build.git_delta import (
    changed_paths,
    commit_exists,
    head_commit,
    is_ancestor_of_head,
    working_tree_dirty,
)
from dummyindex.context.build.manifest import write_manifest
from dummyindex.context.build.meta import read_meta, write_meta
from dummyindex.context.build.scope import scan_root
from dummyindex.context.codex_guidance import (
    is_project_instruction_path,
    project_instruction_paths,
)
from dummyindex.context.domains.config import ConfigError, read_config
from dummyindex.context.domains.drift_acks import (
    DELETED_ACK_SHA,
    drop_feature_acks,
    read_acks,
)
from dummyindex.context.domains.features import PENDING_ENRICHMENT_MARKER
from dummyindex.context.pipeline.io.detect import detect
from dummyindex.context.shared.atomic_io import context_write_lock


class AnchorStatus(str, Enum):
    """How the recorded anchor (``meta.indexed_commit``) relates to the repo.

    ``NONE``: no anchor recorded, or no git to check it. ``OK``: an ancestor of HEAD.
    ``MISSING_FROM_REPO``: unknown SHA (rebased/squashed or never fetched); the delta
    can't be computed, so the report must NOT read as clean. ``NOT_ANCESTOR``: not in
    HEAD's history, so a diff may count other branches' work as drift.
    """

    NONE = "none"
    OK = "ok"
    MISSING_FROM_REPO = "missing_from_repo"
    NOT_ANCESTOR = "not_ancestor"
    # Anchor commit not in this clone, but every feature has a basis: drift is content.
    CONTENT = "content"


@dataclass(frozen=True)
class ReconcileReport:
    """Detection-only summary of how the working tree drifted from the index.

    ``drifted_features`` own a changed or removed file; ``removed_files`` were deleted
    since the anchor; ``unassigned_new_files`` are added paths no feature owns (the
    council places them); ``awaiting_enrichment`` carry a ``.pending-enrichment`` marker,
    read independently of git so the stamp guard sees them. ``indexed_commit`` is the
    anchor (``None`` when meta has none); ``anchor_status`` is its :class:`AnchorStatus`.
    """

    drifted_features: tuple[str, ...] = ()
    removed_files: tuple[str, ...] = ()
    unassigned_new_files: tuple[str, ...] = ()
    awaiting_enrichment: tuple[str, ...] = ()
    indexed_commit: str | None = None
    anchor_status: AnchorStatus = AnchorStatus.NONE
    unreadable_feature_records: tuple[str, ...] = ()

    @property
    def anchor_broken(self) -> bool:
        """The anchor is orphaned (rebase/squash/never-fetched) — drift is
        not computable, so callers must surface a re-baseline path rather than
        a clean all-clear."""
        return self.anchor_status == AnchorStatus.MISSING_FROM_REPO

    @property
    def has_drift(self) -> bool:
        return bool(
            self.drifted_features
            or self.removed_files
            or self.unassigned_new_files
            or self.awaiting_enrichment
            or self.unreadable_feature_records
            or self.anchor_broken
        )


def compute_reconcile_report(context_dir: Path, root: Path) -> ReconcileReport:
    """Build the read-only reconcile report for a built ``.context/``.

    ``context_dir`` is the ``.context/`` directory; ``root`` is the repo
    root the diff runs against. A feature with a committed basis is judged by
    content (:func:`_content_drift`); git history only judges features without one.
    ``removed_files`` lists owned paths only. ``unassigned_new_files`` are added
    paths and indexed code paths that no feature owns. Returns an empty report
    (no raise) when git is unavailable.
    """
    resolved_root = root.resolve()
    scope = scan_root(resolved_root).relative_to(resolved_root)

    def in_scope(path: str) -> bool:
        return scope == Path(".") or Path(path).is_relative_to(scope)

    # Marker-based — independent of git, so it survives the no-anchor /
    # no-git short-circuits below (the stamp guard needs it regardless).
    awaiting = _awaiting_enrichment(context_dir)
    excludes = _reconcile_excludes(context_dir)
    records = _feature_records(context_dir)
    owners = records.owners
    acks = read_acks(context_dir)
    content_drifted, based = _content_drift(records, resolved_root, acks)
    removed = tuple(
        sorted(p for p in owners if in_scope(p) and not (resolved_root / p).is_file())
    )

    indexed = _read_indexed_commit(context_dir)
    if not indexed:
        return ReconcileReport(
            indexed_commit=None,
            awaiting_enrichment=awaiting,
            anchor_status=AnchorStatus.NONE,
            drifted_features=tuple(sorted(content_drifted)),
            unreadable_feature_records=records.unreadable,
        )

    # Orphaned anchor (rebase/squash/never-fetched). Features with a basis are
    # still judged by content; a feature without one cannot be checked, so it drifts.
    if commit_exists(resolved_root, indexed) is False:
        current: set[str] = set()
        for raw in detect(resolved_root / scope).get("files", {}).get("code", []):
            try:
                path = Path(raw).resolve().relative_to(resolved_root).as_posix()
            except ValueError:
                continue
            if not is_non_source_path(
                path, project_root=resolved_root
            ) and not _matches_any(path, excludes):
                current.add(path)
        unbased = {
            feature
            for path, ids in owners.items()
            if in_scope(path)
            for feature in ids
            if feature not in based
        }
        return ReconcileReport(
            indexed_commit=indexed,
            awaiting_enrichment=awaiting,
            anchor_status=(
                AnchorStatus.MISSING_FROM_REPO if unbased else AnchorStatus.CONTENT
            ),
            unassigned_new_files=tuple(sorted(current - owners.keys())),
            removed_files=removed,
            drifted_features=tuple(sorted(content_drifted | unbased)),
            unreadable_feature_records=records.unreadable,
        )

    delta = changed_paths(resolved_root, indexed)
    if delta is None:
        # git absent / not a repo — nothing detectable. (The unknown-anchor
        # case is handled above; here it's a genuinely off-git build.)
        return ReconcileReport(
            indexed_commit=indexed,
            awaiting_enrichment=awaiting,
            anchor_status=AnchorStatus.NONE,
            drifted_features=tuple(sorted(content_drifted)),
            unreadable_feature_records=records.unreadable,
        )

    anchor_status = (
        AnchorStatus.OK
        if is_ancestor_of_head(resolved_root, indexed) is not False
        else AnchorStatus.NOT_ANCESTOR
    )

    codex_instruction_paths = project_instruction_paths(resolved_root)

    def _hidden(path: str) -> bool:
        # dummyindex's own index + tool footprint, plus any user-configured
        # repo-specific noise globs — none of it is feature-ownable work.
        return (
            not in_scope(path)
            or _is_context_path(path)
            or _is_tool_path(
                path,
                project_root=resolved_root,
                instruction_paths=codex_instruction_paths,
            )
            or _matches_any(path, excludes)
        )

    git_drifted = {
        feature
        for path in (*delta.modified, *delta.removed)
        if not _hidden(path)
        for feature in owners.get(path, ())
        if feature not in based
        # Hooks run this: read file bytes only when acks exist.
        and not (acks and _is_acked(acks, feature, resolved_root, path))
    }
    unassigned = tuple(
        sorted(
            p
            for p in set(delta.added) | _indexed_code_paths(context_dir, resolved_root)
            if p not in owners and not _hidden(p)
        )
    )

    return ReconcileReport(
        drifted_features=tuple(sorted(git_drifted | content_drifted)),
        removed_files=removed,
        unassigned_new_files=unassigned,
        awaiting_enrichment=awaiting,
        indexed_commit=indexed,
        anchor_status=anchor_status,
        unreadable_feature_records=records.unreadable,
    )


@dataclass(frozen=True)
class _FeatureRecords:
    """Every ``features/<id>/feature.json`` read once, for ownership and basis checks."""

    owners: dict[str, tuple[str, ...]]
    dirs: dict[str, Path]
    files: dict[str, tuple[str, ...]]
    unreadable: tuple[str, ...]


def _read_record(feature_json: Path) -> tuple[dict | None, str]:
    """``(payload, "")``, or ``(None, why)`` for a record that cannot be used."""
    try:
        payload = json.loads(feature_json.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    if not isinstance(payload, dict):
        return None, "the record is not a JSON object"
    # A string would iterate as characters and silently own nothing.
    if not isinstance(payload.get("files"), (list, type(None))):
        return None, '"files" is not a list'
    return payload, ""


def _feature_records(context_dir: Path) -> _FeatureRecords:
    """Read each feature record. Corrupt ones are listed, not skipped silently."""
    features_dir = context_dir / "features"
    if not features_dir.is_dir():
        return _FeatureRecords({}, {}, {}, ())

    owner_sets: dict[str, set[str]] = {}
    dirs: dict[str, Path] = {}
    files: dict[str, tuple[str, ...]] = {}
    unreadable: list[str] = []
    for feature_json in sorted(features_dir.glob("*/feature.json")):
        rel = feature_json.relative_to(context_dir).as_posix()
        payload, _ = _read_record(feature_json)
        if payload is None:
            unreadable.append(rel)
            continue
        feature_id = payload.get("feature_id") or feature_json.parent.name
        listed = payload.get("files") or []
        owned = tuple(sorted({raw for raw in listed if isinstance(raw, str) and raw}))
        dirs[feature_id] = feature_json.parent
        files[feature_id] = owned
        for raw in owned:
            owner_sets.setdefault(raw, set()).add(feature_id)

    owners = {path: tuple(sorted(ids)) for path, ids in owner_sets.items()}
    return _FeatureRecords(owners, dirs, files, tuple(unreadable))


def differs_from_verified(
    context_dir: Path, root: Path, feature_id: str, rel: str
) -> bool:
    """True when ``feature_id`` owns ``rel`` and it differs from the basis or anchor.

    The verify gate lists such a file even when the drift scan has no row for it.
    """
    records = _feature_records(context_dir)
    fdir = records.dirs.get(feature_id)
    if fdir is None or rel not in records.files.get(feature_id, ()):
        return False
    now = snapshot_files(root, (rel,)).get(rel)
    basis = read_basis(fdir)
    if basis is not None:
        return basis.files.get(rel) != now
    anchor = _read_indexed_commit(context_dir)
    if not anchor or commit_exists(root, anchor) is not True:
        return False
    return now != _sha_at(root, anchor, rel)


def _is_acked(acks: list[dict], feature_id: str, root: Path, rel: str) -> bool:
    """True when ``rel``'s current bytes match an ack of ``feature_id``.

    A deleted file matches the deleted-file sentinel ack.
    """
    try:
        data = (root / rel).read_bytes()
    except FileNotFoundError:
        shas: tuple[str, ...] = (DELETED_ACK_SHA,)
    except OSError:
        return False
    else:
        shas = (basis_sha(data), blob_sha(data), hashlib.sha256(data).hexdigest())
    return any(
        ack.get("feature_id") == feature_id
        and ack.get("path") in (None, rel)
        and ack.get("acked_sha") in shas
        for ack in acks
    )


def _content_drift(
    records: _FeatureRecords, root: Path, acks: list[dict]
) -> tuple[set[str], set[str]]:
    """Return ``(drifted, based)``: features with a basis, and those that drifted."""
    drifted: set[str] = set()
    based: set[str] = set()
    for fid, fdir in records.dirs.items():
        basis = read_basis(fdir)
        if basis is None:
            continue
        based.add(fid)
        current = snapshot_files(root, records.files.get(fid, ()))
        changed = drifted_paths(
            basis,
            current,
            acked=lambda rel, fid=fid: _is_acked(acks, fid, root, rel),
            owned=records.files.get(fid, ()),
        )
        if changed:
            drifted.add(fid)
    return drifted, based


def _indexed_code_paths(context_dir: Path, root: Path) -> set[str]:
    """Code paths in ``map/files.json`` that still exist on disk."""
    try:
        payload = json.loads(
            (context_dir / "map" / "files.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return set()
    if not isinstance(payload, dict) or not isinstance(payload.get("files"), list):
        return set()
    out: set[str] = set()
    for entry in payload["files"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            continue
        if (root / entry["path"]).is_file():
            out.add(entry["path"])
    return out


def _awaiting_enrichment(context_dir: Path) -> tuple[str, ...]:
    """Feature ids carrying a ``.pending-enrichment`` marker (placed, unenriched).

    The marker is an explicit, restart-surviving flag the placement ops drop —
    see ``PENDING_ENRICHMENT_MARKER``. Tolerates an absent ``features/`` dir.
    """
    features_dir = context_dir / "features"
    if not features_dir.is_dir():
        return ()
    ids = {
        marker.parent.name
        for marker in features_dir.glob(f"*/{PENDING_ENRICHMENT_MARKER}")
    }
    return tuple(sorted(ids))


@dataclass(frozen=True)
class StampResult:
    """Outcome of :func:`stamp_reconciled`; ``report`` is the report it decided from.

    ``stamped_commit``: the sha written, else ``None``. ``refused``: blocked by
    un-reconciled work, drift, or an orphaned anchor. ``off_git``: no HEAD (a no-op, not
    an error). ``dirty_source``: uncommitted source outside ``.context/`` will re-surface
    as drift. ``bootstrapped``: no prior anchor, so older staleness won't show.
    ``invalid_to``: ``--to`` named an unknown commit. ``write_error``: a manifest or meta
    write failed; the anchor did not move. Refusals and no-ops write nothing.
    """

    report: ReconcileReport
    stamped_commit: str | None = None
    refused: bool = False
    off_git: bool = False
    dirty_source: bool = False
    bootstrapped: bool = False
    invalid_to: bool = False
    write_error: str | None = None


def stamp_reconciled(
    context_dir: Path,
    root: Path,
    *,
    force: bool = False,
    to_commit: str | None = None,
) -> StampResult:
    """Advance ``meta.indexed_commit`` to HEAD, or re-baseline to a validated ``to_commit``.

    Refuses (unless ``force``) while any file is unassigned, any feature awaits
    enrichment, or any ``feature.json`` is unreadable. Without ``to_commit`` it also
    refuses while any feature is drifted or the anchor is orphaned. The stamp never
    writes a basis; :func:`verify_feature` does. It writes ``cache/manifest.json``
    first and ``meta.json`` last, so a failed write leaves the old anchor in place.
    Holds ``context_write_lock``. Off-git is a no-op.
    """
    root = root.resolve()
    with context_write_lock(context_dir):
        return _stamp_locked(context_dir, root, force=force, to_commit=to_commit)


def _stamp_locked(
    context_dir: Path, root: Path, *, force: bool, to_commit: str | None
) -> StampResult:
    report = compute_reconcile_report(context_dir, root)

    if to_commit is not None and commit_exists(root, to_commit) is not True:
        # An explicit re-baseline target the repo doesn't have — refuse,
        # write nothing (the caller maps invalid_to → exit 2).
        return StampResult(report=report, invalid_to=True)

    blocked = bool(
        report.unassigned_new_files
        or report.awaiting_enrichment
        or report.unreadable_feature_records
    )
    drift_blocked = bool(report.drifted_features) and to_commit is None
    # An orphaned anchor reads as broken; only an explicit --to (re-baseline)
    # or --force may advance past it.
    if report.anchor_broken and to_commit is None and not force:
        return StampResult(report=report, refused=True)
    if (blocked or drift_blocked) and not force:
        return StampResult(report=report, refused=True)

    target = to_commit if to_commit is not None else head_commit(root)
    if target is None:
        return StampResult(report=report, off_git=True)

    meta_path = context_dir / "meta.json"
    if not meta_path.is_file():
        return StampResult(report=report)
    try:
        meta = read_meta(meta_path)
    except (ValueError, json.JSONDecodeError, OSError):
        return StampResult(report=report)
    try:
        _write_stamp_manifest(context_dir, root)
        write_meta(meta_path, meta.with_updates(indexed_commit=target))
    except OSError as exc:
        return StampResult(report=report, write_error=f"{type(exc).__name__}: {exc}")

    return StampResult(
        report=report,
        stamped_commit=target,
        dirty_source=bool(working_tree_dirty(root)),
        bootstrapped=report.indexed_commit is None and to_commit is None,
    )


def _write_stamp_manifest(context_dir: Path, root: Path) -> None:
    """Rewrite ``cache/manifest.json`` for the bytes the docs now describe.

    Same file set as ``runner.build_all``. A non-OSError failure only warns, since
    the anchor still moves. An OSError propagates, so the stamp keeps the old anchor.
    """
    import warnings

    try:
        detection = detect(scan_root(root))
        raw_code = (detection.get("files", {}) or {}).get("code", []) or []
        code_files = [Path(p) for p in raw_code]
        manifest_files: list[Path] = list(code_files) + collect_doc_paths(
            detection, root, ()
        )
        write_manifest(context_dir, root=root, files=manifest_files)
    except OSError:
        raise
    except Exception as exc:
        warnings.warn(
            f"manifest write failed: {exc!r}; drift detection disabled", stacklevel=2
        )


class VerifyStatus(str, Enum):
    """Outcome of :func:`verify_feature`."""

    VERIFIED = "verified"
    ALREADY_CLEAN = "already_clean"
    UNKNOWN_FEATURE = "unknown_feature"
    UNREADABLE_RECORD = "unreadable_record"
    AWAITING_ENRICHMENT = "awaiting_enrichment"
    DOCS_UNCHANGED = "docs_unchanged"
    WRITE_FAILED = "write_failed"


@dataclass(frozen=True)
class VerifyResult:
    """``drifted_paths`` lists the changed files for ``DOCS_UNCHANGED``.

    ``warning`` is set when a verified first basis has no docs-change proof, because
    git cannot resolve the anchor or the source change.
    """

    feature_id: str
    status: VerifyStatus
    drifted_paths: tuple[str, ...] = ()
    error: str | None = None
    warning: str | None = None


def verify_feature(context_dir: Path, root: Path, feature_id: str) -> VerifyResult:
    """Record one feature's basis after its docs were reviewed. Holds the write lock.

    A feature with no basis must pass :func:`_first_verify_gate`. With a basis and
    unchanged docs, a changed owned file returns ``DOCS_UNCHANGED`` and writes nothing,
    so the agent must update the docs or ack the file. A docs change always rewrites
    the basis, so an old doc edit never counts as proof for a later source change.
    """
    root = root.resolve()
    with context_write_lock(context_dir):
        return _verify_locked(context_dir, root, feature_id)


def _verify_locked(context_dir: Path, root: Path, feature_id: str) -> VerifyResult:
    records = _feature_records(context_dir)
    fdir = records.dirs.get(feature_id)
    if fdir is None:
        rel = f"features/{feature_id}/feature.json"
        if rel not in records.unreadable:
            return VerifyResult(feature_id, VerifyStatus.UNKNOWN_FEATURE)
        _, why = _read_record(context_dir / rel)
        return VerifyResult(feature_id, VerifyStatus.UNREADABLE_RECORD, error=why)
    if (fdir / PENDING_ENRICHMENT_MARKER).exists():
        return VerifyResult(feature_id, VerifyStatus.AWAITING_ENRICHMENT)

    current = snapshot_files(root, records.files.get(feature_id, ()))
    docs = snapshot_docs(fdir)
    old = read_basis(fdir)
    if old is not None and docs == old.docs:
        acks = read_acks(context_dir)
        paths = drifted_paths(
            old,
            current,
            acked=lambda rel: _is_acked(acks, feature_id, root, rel),
            owned=records.files.get(feature_id, ()),
        )
        if not paths:
            return VerifyResult(feature_id, VerifyStatus.ALREADY_CLEAN)
        return VerifyResult(feature_id, VerifyStatus.DOCS_UNCHANGED, drifted_paths=paths)

    warning = None
    if old is None:
        refusal, warning = _first_verify_gate(
            context_dir, root, fdir, feature_id, records.files.get(feature_id, ()), docs, current
        )
        if refusal is not None:
            return refusal
    try:
        write_basis(fdir, FeatureBasis(feature_id, current, docs, head_commit(root)))
        drop_feature_acks(context_dir, feature_id)
    except OSError as exc:
        return VerifyResult(feature_id, VerifyStatus.WRITE_FAILED, error=str(exc))
    return VerifyResult(feature_id, VerifyStatus.VERIFIED, warning=warning)


# Paths per git call: Windows caps a command line at 32767 characters.
_LOG_BATCH = 100


def _git_out(root: Path, *args: str) -> bytes | None:
    """Raw stdout of a read-only git command, or ``None`` when it fails."""
    r = subprocess.run(["git", *args], cwd=str(root), capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_show(root: Path, commit: str, rel: str) -> bytes | None:
    """Bytes of ``rel`` at ``commit``, or ``None`` when absent there."""
    return _git_out(root, "show", f"{commit}:{rel}")


def _sha_at(root: Path, commit: str, rel: str) -> str | None:
    """``basis_sha`` of ``rel`` at ``commit``, or ``None`` when absent there."""
    raw = _git_show(root, commit, rel)
    return None if raw is None else basis_sha(raw)


def _doc_proof_base(
    root: Path, anchor: str, rels: list[str], current: dict[str, str]
) -> str | None:
    """The commit whose docs predate the latest change of ``rels`` since ``anchor``.

    HEAD while a change is uncommitted. Else the first parent of the commit that holds
    it, so a doc in that commit is newer; the commit itself when git shows no parent.
    ``None`` when git shows no such commit.
    """
    head = head_commit(root)
    if head is None:
        return None
    if any(current.get(rel) != _sha_at(root, head, rel) for rel in rels):
        return head
    found: list[str] = []
    for i in range(0, len(rels), _LOG_BATCH):
        # Literal: a path like ``app/[id].tsx`` must not match as a glob.
        out = _git_out(
            root,
            "--literal-pathspecs",
            "log",
            "-1",
            "--topo-order",
            "--format=%H",
            f"{anchor}..{head}",
            "--",
            *rels[i : i + _LOG_BATCH],
        )
        found += (out or b"").decode("ascii").split()
    if len(found) > 1:
        out = _git_out(root, "rev-list", "-1", "--topo-order", *found)
        found = (out or b"").decode("ascii").split()
    if not found:
        return None
    out = _git_out(root, "rev-parse", "--verify", "--quiet", f"{found[0]}^1^{{commit}}")
    return (out or b"").decode("ascii").strip() or found[0]


def _first_verify_gate(
    context_dir: Path,
    root: Path,
    fdir: Path,
    feature_id: str,
    owned: tuple[str, ...],
    docs: dict[str, str],
    current: dict[str, str],
) -> tuple[VerifyResult | None, str | None]:
    """Docs-change proof for a feature's first basis.

    Returns ``(refusal, warning)``. An owned file that differs from the anchor and has no
    ack needs a core doc that differs from its content before the last such source
    change. Not the anchor: on an old anchor almost every doc differs from it. When git
    cannot resolve either commit, the basis is recorded with a warning.
    """
    unproven = f"so the first basis of feature {feature_id} has no docs-change proof."
    anchor = _read_indexed_commit(context_dir)
    if not anchor or commit_exists(root, anchor) is not True:
        return None, f"the anchor commit is not in this clone, {unproven}"
    acks = read_acks(context_dir)
    changed = sorted(
        rel
        for rel in owned
        if current.get(rel) != _sha_at(root, anchor, rel)
        and not _is_acked(acks, feature_id, root, rel)
    )
    if not changed:
        return None, None
    since = _doc_proof_base(root, anchor, changed, current)
    if since is None:
        return None, f"no commit since the anchor holds the source change, {unproven}"
    doc_dir = fdir.resolve().relative_to(root).as_posix()
    # A feature with no core doc has only its legacy docs to prove with.
    for name in [n for n in CORE_DOC_NAMES if n in docs] or docs:
        if _sha_at(root, since, f"{doc_dir}/{name}") != docs[name]:
            return None, None
    return (
        VerifyResult(
            feature_id, VerifyStatus.DOCS_UNCHANGED, drifted_paths=tuple(changed)
        ),
        None,
    )


# Legacy v1 doc-basis cache: read by the drift scanner for features without a v2
# basis. Never written any more.
DOC_BASIS_REL = Path("cache") / "doc-basis.json"
DOC_BASIS_VERSION = 1


def _read_indexed_commit(context_dir: Path) -> str | None:
    """Read ``indexed_commit`` from ``meta.json``, tolerating a missing field.

    Returns ``None`` when meta is absent, unreadable, or carries no
    ``indexed_commit``. Never raises.
    """
    meta_path = context_dir / "meta.json"
    try:
        raw = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(raw, dict):
        return None
    value = raw.get("indexed_commit")
    return value if isinstance(value, str) and value else None


def _file_owners(context_dir: Path) -> dict[str, tuple[str, ...]]:
    """Map every repo-relative file path to the feature ids that own it."""
    return _feature_records(context_dir).owners


def _is_context_path(path: str) -> bool:
    """True for the index's own files, so its churn isn't reported as new."""
    return path == ".context" or path.startswith(".context/")


# dummyindex's own install + equip footprint. The taxonomy can never own agent/skill/
# command wiring, so these trees and host-instruction files at any depth are excluded
# from the reconcile delta and drift report.
_TOOL_DIR_NAMES: frozenset[str] = frozenset(
    {".claude", ".agents", ".codex", ".claude-design"}
)


def _is_tool_path(
    path: str,
    *,
    project_root: Path | None = None,
    instruction_paths: Iterable[str] | None = None,
) -> bool:
    """True for dummyindex's own host wiring and design artifacts.

    Claude wiring lives under ``.claude/``; Codex skills live under
    ``.agents/``, native config and custom agents under ``.codex/``, and its
    durable project guidance uses the first active standard or configured
    fallback filename from the root or a nested directory. None is
    feature-ownable source.
    """
    parts = path.split("/")
    instruction_root = project_root if project_root is not None else Path(".")
    return any(part in _TOOL_DIR_NAMES for part in parts) or (
        is_project_instruction_path(
            path,
            instruction_root,
            instruction_paths=instruction_paths,
        )
    )


def is_non_source_path(path: str, *, project_root: Path | None = None) -> bool:
    """True when ``path`` is dummyindex's own footprint, not user source.

    The shared predicate: under ``.context`` or the tool footprint (:func:`_is_tool_path`).
    The reconcile delta, drift report and Stop gate share it, so editing only the index
    or host wiring never counts as drifted code.
    """
    return _is_context_path(path) or _is_tool_path(path, project_root=project_root)


def _matches_any(path: str, globs: tuple[str, ...]) -> bool:
    """True when ``path`` matches any user-configured ``reconcile_exclude`` glob."""
    return any(fnmatch(path, g) for g in globs)


def _reconcile_excludes(context_dir: Path) -> tuple[str, ...]:
    """The user's ``reconcile_exclude`` globs from ``.context/config.json``.

    Empty when there's no config, the field is absent, or the config is
    malformed — the exclusion is a convenience knob, never a hard dependency,
    so a bad config must not crash the read-only report.
    """
    try:
        cfg = read_config(context_dir)
    except ConfigError:
        return ()
    return cfg.reconcile_exclude if cfg is not None else ()
