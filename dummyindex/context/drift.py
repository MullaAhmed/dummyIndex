"""Drift detection — the SessionStart "refresh" signal behind ``context plan-update``.

1. Basis drift: a source file whose content differs from its feature's committed v2
   basis (``features/<id>/basis.json``). Only ``reconcile-stamp --feature`` writes it.
   Features without a basis fall back to the legacy cache, the manifest, then mtime.
2. Commit-anchored signals from the reconcile report: unassigned new files, committed
   modifications, unreadable feature records, and awaiting-enrichment markers.

Nothing here writes ``.context/``; the hook only reports.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from dummyindex.context.build.doc_basis import (
    CORE_DOC_NAMES,
    FEATURE_DOC_NAMES,
    basis_sha,
    blob_sha,
    read_basis,
)
from dummyindex.context.build.manifest import read_manifest
from dummyindex.context.build.reconcile import (
    DOC_BASIS_REL,
    DOC_BASIS_VERSION,
    _feature_records,
    compute_reconcile_report,
)
from dummyindex.context.domains.drift_acks import DELETED_ACK_SHA, read_acks
from dummyindex.context.pipeline.io.detect import detect


@dataclass(frozen=True)
class DriftRow:
    """One source file that's newer than the feature docs describing it."""

    rel_path: str
    feature_id: str


@dataclass(frozen=True)
class DriftReport:
    """Result of a drift scan.

    ``rows``: renderable mtime rows (basis-matched files suppressed, acked rows
    dropped). Commit-anchored: ``unassigned_new_files`` (empty off-git),
    ``awaiting_enrichment``, ``drifted_features`` (features whose files were
    committed since reconcile). Counters, never drift: ``suppressed_count`` (distinct
    files whose blob sha equals their doc-basis entry), ``acked_count`` (``drift-ack``).
    """

    rows: tuple[DriftRow, ...]
    unassigned_new_files: tuple[str, ...] = ()
    awaiting_enrichment: tuple[str, ...] = ()
    drifted_features: tuple[str, ...] = ()
    suppressed_count: int = 0
    acked_count: int = 0
    unreadable_feature_records: tuple[str, ...] = ()

    @property
    def has_drift(self) -> bool:
        return bool(
            self.rows
            or self.unassigned_new_files
            or self.awaiting_enrichment
            or self.drifted_features
            or self.unreadable_feature_records
        )

    def by_feature(self) -> dict[str, tuple[str, ...]]:
        grouped: dict[str, list[str]] = defaultdict(list)
        for r in self.rows:
            grouped[r.feature_id].append(r.rel_path)
        return {fid: tuple(sorted(paths)) for fid, paths in grouped.items()}


def compute_badge(report: DriftReport) -> str:
    """Map a ``DriftReport`` to a short statusline badge string.

    Pure; the CLI boundary writes the badge cache. No drift → ``"[ctx ✓]"``; else a
    labeled count ``[ctx: E edited · A anchored]``: ``E`` = distinct edited source
    files, ``A`` = unassigned new files + awaiting-enrichment features +
    ``drifted_features`` not already named by an mtime row. Zero segments are
    omitted (``[ctx: N edited]``, ``[ctx: N anchored]``).
    """
    if not report.has_drift:
        return "[ctx ✓]"
    mtime_features = set(report.by_feature())
    extra_drifted = set(report.drifted_features) - mtime_features
    edited = len({r.rel_path for r in report.rows})
    anchored = (
        len(report.unassigned_new_files)
        + len(report.awaiting_enrichment)
        + len(extra_drifted)
        + len(report.unreadable_feature_records)
    )
    segments = []
    if edited:
        segments.append(f"{edited} edited")
    if anchored:
        segments.append(f"{anchored} anchored")
    if not segments:  # pragma: no cover — has_drift implies at least one
        return "[ctx ✓]"
    return f"[ctx: {' · '.join(segments)}]"


def compute_drift(project_root: Path) -> DriftReport:
    """Scan ``project_root`` for source files that drifted from their feature docs.

    Per (feature, file), in order: a v2 basis (content hash, LF-normalized) decides when
    the feature has one; else a legacy v1 blob sha; else the manifest, then mtime against
    the oldest core doc. Unreadable bytes fall back to mtime. Valid ``drift-ack`` entries
    drop rows last. ``rows`` is empty when ``features/`` is missing, no file maps to a
    feature, or nothing drifted.
    """
    project_root = project_root.resolve()
    context_dir = project_root / ".context"
    features_dir = context_dir / "features"
    if not features_dir.is_dir():
        return DriftReport(rows=())

    # Commit-anchored signals, computed once (awaiting works off-git: it scans
    # markers, not a diff).
    reconcile = compute_reconcile_report(context_dir, project_root)
    unreadable = reconcile.unreadable_feature_records

    records = _feature_records(context_dir)
    file_to_features: dict[str, set[str]] = {
        path: set(ids) for path, ids in records.owners.items()
    }
    if not file_to_features:
        return DriftReport(
            rows=(),
            unassigned_new_files=reconcile.unassigned_new_files,
            awaiting_enrichment=reconcile.awaiting_enrichment,
            drifted_features=reconcile.drifted_features,
            unreadable_feature_records=unreadable,
        )

    v2 = {
        fid: basis.files
        for fid, fdir in records.dirs.items()
        if (basis := read_basis(fdir)) is not None
    }

    detection = detect(project_root)
    files_dict = detection.get("files", {}) or {}
    source_paths: list[Path] = []
    for ftype in ("code", "document", "paper"):
        for raw in files_dict.get(ftype, []) or []:
            source_paths.append(Path(raw))

    # Absent or unreadable caches degrade to empty maps → conservative report.
    manifest_shas = _manifest_shas(context_dir)
    doc_basis = _read_doc_basis(context_dir)
    ack_entries = read_acks(context_dir)

    feature_mtime_cache: dict[str, float] = {}
    data_by_rel: dict[str, bytes | None] = {}
    src_by_rel: dict[str, Path] = {}
    rows: list[DriftRow] = []
    deleted_rels: set[str] = set()
    suppressed: set[str] = set()
    for src in source_paths:
        rel = _rel_or_none(src, project_root)
        if rel is None or rel not in file_to_features:
            continue
        try:
            src_mtime = src.stat().st_mtime
        except OSError:
            continue
        src_by_rel.setdefault(rel, src)
        if rel not in data_by_rel:
            try:
                data_by_rel[rel] = src.read_bytes()
            except OSError:
                data_by_rel[rel] = None  # unreadable → mtime heuristic for every owner
        data = data_by_rel[rel]

        fallback: list[str] = []
        for feature_id in sorted(file_to_features[rel]):
            if feature_id in v2:
                if data is None:
                    fallback.append(feature_id)
                elif v2[feature_id].get(rel) == basis_sha(data):
                    suppressed.add(rel)
                else:
                    rows.append(DriftRow(rel_path=rel, feature_id=feature_id))
            elif rel in doc_basis.get(feature_id, {}):
                if data is None:
                    fallback.append(feature_id)
                elif blob_sha(data) == doc_basis[feature_id][rel]:
                    suppressed.add(rel)
                else:
                    rows.append(DriftRow(rel_path=rel, feature_id=feature_id))
            else:
                fallback.append(feature_id)
        if not fallback or _content_unchanged(src, manifest_shas.get(rel)):
            continue
        for feature_id in fallback:
            doc_mtime = feature_mtime_cache.get(feature_id)
            if doc_mtime is None:
                doc_mtime = _docs_fresh_mtime(features_dir / feature_id)
                feature_mtime_cache[feature_id] = doc_mtime
            if src_mtime > doc_mtime:
                rows.append(DriftRow(rel_path=rel, feature_id=feature_id))

    def _ack_shas(rel: str) -> tuple[str, ...]:
        if rel in deleted_rels:
            return (DELETED_ACK_SHA,)
        data = data_by_rel.get(rel)
        if data is None:
            return ()
        return (basis_sha(data), blob_sha(data), hashlib.sha256(data).hexdigest())

    # An owned file the basis knows, now deleted, is drift until it is acked.
    for fid, basis_files in v2.items():
        for rel in records.files.get(fid, ()):
            if rel in basis_files and not (project_root / rel).exists():
                deleted_rels.add(rel)
                rows.append(DriftRow(rel_path=rel, feature_id=fid))

    rows, acked_count = _drop_acked_rows(rows, ack_entries, _ack_shas)

    rows.sort(key=lambda r: (r.feature_id, r.rel_path))
    return DriftReport(
        rows=tuple(rows),
        unassigned_new_files=reconcile.unassigned_new_files,
        awaiting_enrichment=reconcile.awaiting_enrichment,
        drifted_features=reconcile.drifted_features,
        suppressed_count=len(suppressed),
        acked_count=acked_count,
        unreadable_feature_records=unreadable,
    )


def render_drift_summary(report: DriftReport) -> str:
    """Build the markdown body the SessionStart hook prints to stdout.

    Empty when ``report`` has no drift (caller suppresses output). Up to four
    compact sections: mtime-edited docs, unplaced new files, awaiting enrichment,
    committed modifications. A drifted feature already named by the mtime section
    isn't repeated.
    """
    if not report.has_drift:
        return ""

    extra_drifted = tuple(
        fid for fid in report.drifted_features if fid not in report.by_feature()
    )

    lines = ["## .context/ drift report", ""]
    if report.rows:
        lines.extend(_render_mtime_section(report))
    if report.unassigned_new_files:
        lines.extend(_render_unassigned_section(report.unassigned_new_files))
    if report.awaiting_enrichment:
        lines.extend(_render_awaiting_section(report.awaiting_enrichment))
    if extra_drifted:
        lines.extend(_render_drifted_features_section(extra_drifted))
    if report.unreadable_feature_records:
        lines.extend(_render_unreadable_section(report.unreadable_feature_records))
    if report.has_drift:
        lines.append("")
        if report.unassigned_new_files or report.awaiting_enrichment or extra_drifted:
            lines.append(
                "_New, unenriched or committed changes clear only when you reconcile: "
                "run `reconcile-stamp --feature <id>` for each updated feature, then "
                "`reconcile-stamp` to advance the anchor._"
            )
        lines.append(
            "_To clear a feature, update its docs (`/dummyindex --recouncil <feature-id>` "
            "on Claude, `$dummyindex --recouncil <feature-id>` on Codex), then run `dummyindex context "
            "reconcile-stamp --feature <id>`. If that command refuses because the docs "
            "did not change and no doc update is needed, run `dummyindex context "
            'drift-ack --feature <id> --path <file> --reason "<why>"` for each file '
            "it lists._"
        )
    return "\n".join(_collapse_blank_runs(lines))


def _collapse_blank_runs(lines: list[str]) -> list[str]:
    """Collapse any run of ≥2 blank lines to one.

    Sections add their own spacing, so a report without the mtime section would
    otherwise emit two consecutive blanks after the header.
    """
    out: list[str] = []
    for line in lines:
        if line == "" and out and out[-1] == "":
            continue
        out.append(line)
    return out


def _render_mtime_section(report: DriftReport) -> list[str]:
    """The edited-since-docs section (mtime signal, heuristic-decay).

    Rows are the edited class only (basis-matched noise was suppressed at scan
    time); a one-line note counts suppressed files when any were held back.
    """
    grouped = report.by_feature()
    feature_count = len(grouped)
    # Count distinct files, not (feature, file) rows — a file owned by several
    # features contributes one row each and would otherwise inflate the count.
    file_count = len({r.rel_path for r in report.rows})
    # The nudge names only current docs; legacy ones (architecture.md, …) still
    # count toward freshness via `_FEATURE_DOC_NAMES`.
    lines = [
        "### Edited since docs",
        "",
        (
            f"{file_count} source file{'s' if file_count != 1 else ''} "
            f"across {feature_count} feature{'s' if feature_count != 1 else ''} "
            "have been edited since the matching `.context/features/<id>/` "
            "docs were last touched. If your current task overlaps any of "
            "these features, review and update the relevant docs "
            "(`spec.md`, `plan.md`, `concerns.md`, "
            "`flows/*.md`) so `.context/` stays a reliable answer to "
            '"how does this code work?".'
        ),
        "",
    ]
    if report.suppressed_count > 0:
        n = report.suppressed_count
        lines.append(
            f"_{n} mtime-touched file{'s' if n != 1 else ''} matched their "
            "doc-basis and were suppressed._"
        )
        lines.append("")
    for feature_id in sorted(grouped):
        paths = grouped[feature_id]
        lines.append(f"- **{feature_id}** — {', '.join(paths)}")
    return lines


def _render_unassigned_section(paths: tuple[str, ...]) -> list[str]:
    """New files owned by no feature — the council decides where they go."""
    lines = [
        "",
        "### New files not yet in any feature",
        "",
        (
            f"{len(paths)} file(s) added since the index was last reconciled "
            "are owned by no feature. The reconcile procedure decides where "
            "each belongs (a new feature, or attached to an existing one)."
        ),
        "",
    ]
    lines.extend(f"- `{p}`" for p in paths)
    return lines


def _render_awaiting_section(feature_ids: tuple[str, ...]) -> list[str]:
    """Features a reconcile placed but did not finish enriching."""
    lines = [
        "",
        "### Features awaiting enrichment",
        "",
        (
            f"{len(feature_ids)} feature(s) were placed by a reconcile but not "
            "yet enriched (they carry a `.pending-enrichment` marker). Enrich "
            "them, then `dummyindex context mark-enriched --feature <id>`."
        ),
        "",
    ]
    lines.extend(f"- **{fid}**" for fid in feature_ids)
    return lines


def _render_drifted_features_section(feature_ids: tuple[str, ...]) -> list[str]:
    """Features owning files modified + committed since the last reconcile."""
    lines = [
        "",
        "### Features with committed modifications",
        "",
        (
            f"{len(feature_ids)} feature(s) own files that were modified and "
            "committed since the index was last reconciled. The reconcile "
            "procedure refreshes their docs against the committed changes; this "
            "signal clears when you run `reconcile-stamp --feature <id>` after you "
            "update its docs."
        ),
        "",
    ]
    lines.extend(f"- **{fid}**" for fid in feature_ids)
    return lines


def _docs_fresh_mtime(feature_dir: Path) -> float:
    """Oldest mtime across the feature's core docs, so one fresh doc never clears a row.

    Falls back to the other feature docs when no core doc exists. Returns 0.0 when no
    doc exists, so every source change is drift: the feature hasn't been authored.
    """
    mtimes = _existing_mtimes(feature_dir, CORE_DOC_NAMES)
    if not mtimes:
        mtimes = _existing_mtimes(feature_dir, FEATURE_DOC_NAMES)
    return min(mtimes, default=0.0)


def _existing_mtimes(feature_dir: Path, names: tuple[str, ...]) -> list[float]:
    out: list[float] = []
    for name in names:
        try:
            out.append((feature_dir / name).stat().st_mtime)
        except OSError:
            continue
    return out


def _render_unreadable_section(paths: tuple[str, ...]) -> list[str]:
    """Feature records that failed to parse. Their files are not checked for drift."""
    lines = [
        "",
        "### Unreadable feature records",
        "",
        (
            f"{len(paths)} feature record(s) cannot be read. Their files are not "
            "checked for drift. Fix or regenerate each `feature.json`:"
        ),
        "",
    ]
    lines.extend(f"- `{p}`" for p in paths)
    return lines


def _manifest_shas(context_dir: Path) -> dict[str, str]:
    """Repo-relative path → sha256 from ``cache/manifest.json``.

    Empty when the manifest is absent or unreadable, so the cross-check is a no-op
    (mtime only), never a crash. The manifest is the only content-true staleness
    oracle; the commit anchor tracks reconciliation and mtime is a nudge.
    """
    try:
        manifest = read_manifest(context_dir)
    except (OSError, json.JSONDecodeError, ValueError, KeyError):
        return {}
    if manifest is None:
        return {}
    return {rel: entry.sha256 for rel, entry in manifest.files.items()}


def _read_doc_basis(context_dir: Path) -> dict[str, dict[str, str]]:
    """Feature id → {rel_path: blob sha} from ``cache/doc-basis.json``.

    An absent file, bad JSON, wrong shape or unknown ``basis_version`` degrades to
    ``{}`` (classification falls back to manifest → mtime), never a crash. Only
    ``reconcile-stamp`` writes it, so absence means "no stamp yet".
    """
    path = context_dir / DOC_BASIS_REL
    if not path.exists():
        return {}
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError, OSError):
        return {}
    if not isinstance(obj, dict) or obj.get("basis_version") != DOC_BASIS_VERSION:
        return {}
    features = obj.get("features")
    if not isinstance(features, dict):
        return {}
    basis: dict[str, dict[str, str]] = {}
    for fid, files in features.items():
        if not isinstance(fid, str) or not isinstance(files, dict):
            continue
        shas = {
            rel: sha
            for rel, sha in files.items()
            if isinstance(rel, str) and isinstance(sha, str) and rel and sha
        }
        if shas:
            basis[fid] = shas
    return basis


def _drop_acked_rows(
    rows: list[DriftRow],
    ack_entries: list[dict],
    sha_resolver,
) -> tuple[list[DriftRow], int]:
    """Drop rows covered by a still-valid ack; return (kept rows, dropped count).

    An ack matches on feature id, ``path`` (unset = feature-wide) and a current sha
    equal to ``acked_sha``, so any edit expires it. Acks carry git blob shas on-git,
    content sha256 off-git; ``sha_resolver(rel)`` returns both, or ``()`` for an
    unreadable file (never suppressed).
    """
    if not rows or not ack_entries:
        return rows, 0
    kept: list[DriftRow] = []
    dropped = 0
    for row in rows:
        shas = sha_resolver(row.rel_path)
        valid = any(
            entry.get("feature_id") == row.feature_id
            and entry.get("path") in (None, row.rel_path)
            and isinstance(entry.get("acked_sha"), str)
            and entry["acked_sha"] in shas
            for entry in ack_entries
        )
        if valid:
            dropped += 1
        else:
            kept.append(row)
    return kept, dropped


def _content_unchanged(src: Path, manifest_sha: str | None) -> bool:
    """True when ``src``'s current sha256 matches its manifest entry.

    A match means an mtime newer than the docs is a git-operation artefact. No
    manifest entry or an unhashable file returns ``False``: on doubt, report.
    """
    if not manifest_sha:
        return False
    try:
        data = src.read_bytes()
    except OSError:
        return False
    return hashlib.sha256(data).hexdigest() == manifest_sha


def _rel_or_none(path: Path, root: Path) -> str | None:
    p = path if path.is_absolute() else (root / path)
    try:
        return p.resolve().relative_to(root).as_posix()
    except (ValueError, OSError):
        return None
