"""Rebuild `.context/features/INDEX.json`, `INDEX.md` and `graph.json` from disk.

`features/<id>/feature.json` is the one record of a feature; INDEX.json is a
derived copy, so it is always rebuilt (`rebuild_index`), never patched. Called by
`dummyindex context refresh-indexes` and every placement op, so the top-level
navigation stays in sync.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dummyindex.context.export.storage import read_graph_payload
from dummyindex.context.output.viewer import render_viewer_html
from dummyindex.context.pipeline.enums import ConfidenceLevel

from .constants import SCHEMA_VERSION
from .errors import FeatureRenameError
from .helpers import _project_name, _write_json, _write_text
from .models import Feature, Flow, FlowStep
from .render import _graph_view
from .scan import load_seed_rank


@dataclass(frozen=True)
class IndexRebuild:
    """Outcome of :func:`rebuild_index`; ``index`` is what is (or would be) on disk."""

    index: dict[str, Any]
    changed: bool
    added: tuple[str, ...]
    removed: tuple[str, ...]
    warnings: tuple[str, ...]
    # Features whose feature.json got name/summary/confidence from the old index.
    backfilled: tuple[str, ...] = ()
    # Structural faults in the INDEX.json found on disk (what `check` fails on).
    problems: tuple[str, ...] = ()


def load_features(features_dir: Path) -> tuple[tuple[Feature, ...], tuple[str, ...]]:
    """Read every ``features/<id>/feature.json`` into a ``Feature``, sorted by id.

    The folder name is the id: rename keeps the two equal, and the index path
    points at the folder. A dir without ``feature.json`` is not a feature
    (``symbol-graph.parts/``). An unreadable record is skipped with a warning,
    never silently. Raises ``FileNotFoundError`` if ``features_dir`` is absent.
    """
    records, warnings, _ = _read_records(features_dir)
    return tuple(_feature_from(d, fp) for d, fp in records), warnings


def _read_records(
    features_dir: Path,
) -> tuple[list[tuple[Path, dict[str, Any]]], tuple[str, ...], tuple[str, ...]]:
    """``(records, warnings, dropped)``; records are ``(folder, feature.json payload)``.

    Sorted by folder. ``dropped`` names each ``feature.json`` left out because it
    is unreadable or not an object.
    """
    if not features_dir.is_dir():
        raise FileNotFoundError(features_dir)
    records: list[tuple[Path, dict[str, Any]]] = []
    warnings: list[str] = []
    dropped: list[str] = []
    for feat_dir in sorted(p for p in features_dir.iterdir() if p.is_dir()):
        feature_json = feat_dir / "feature.json"
        if not feature_json.is_file():
            continue
        rel = f"features/{feat_dir.name}/feature.json"
        try:
            fp = json.loads(feature_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            warnings.append(f"{rel} unreadable: {exc}")
            dropped.append(rel)
            continue
        if not isinstance(fp, dict):
            warnings.append(f"{rel} is not an object")
            dropped.append(rel)
            continue
        declared = fp.get("feature_id")
        if declared != feat_dir.name:
            warnings.append(
                f"features/{feat_dir.name}/feature.json has feature_id {declared!r}; "
                "using the folder name"
            )
        records.append((feat_dir, fp))
    return records, tuple(warnings), tuple(dropped)


def _feature_from(feat_dir: Path, fp: dict[str, Any]) -> Feature:
    return Feature(
        feature_id=feat_dir.name,
        kind=fp.get("kind", "community"),
        name=fp.get("name") or feat_dir.name,
        summary=fp.get("summary"),
        members=tuple(fp.get("members") or ()),
        files=tuple(fp.get("files") or ()),
        entry_points=tuple(fp.get("entry_points") or ()),
        flow_ids=tuple(fp.get("flow_ids") or ()),
        confidence=fp.get("confidence", ConfidenceLevel.EXTRACTED),
    )


def rebuild_index(context_dir: Path, *, write: bool = True) -> IndexRebuild:
    """Derive ``features/INDEX.json`` from the ``feature.json`` files.

    Sorted by id, one entry per feature dir, so a spliced, duplicated or stale
    index heals. Top-level keys other than ``features`` / ``flow_count`` /
    ``schema_version`` carry over. Legacy migration: a ``feature.json`` that
    lacks ``name`` / ``summary`` / ``confidence`` gets them from the old index
    entry first (never overwriting a key it has), so the derivation loses
    nothing. Writes only on change; ``write=False`` is a dry run. Lock-free:
    callers wrap multi-step writes in ``context_write_lock``. Raises
    ``FileNotFoundError`` if ``features/`` is absent, and ``FeatureRenameError``
    before any write when a ``feature.json`` is unreadable (the index would drop it).
    """
    return _rebuild_index(context_dir / "features", write=write)


def ensure_records_readable(features_dir: Path, *, exempt: str | None = None) -> None:
    """Raise ``FeatureRenameError`` when a ``feature.json`` is unreadable.

    The pre-write guard for every op that ends in a rebuild: an index rebuild
    refuses to run over such a record, and by then the op has already moved or
    rewritten files. ``exempt`` names a feature the op deletes, so
    ``remove --force`` can still clear a corrupt folder. A missing ``features/``
    passes.
    """
    if not features_dir.is_dir():
        return
    _, _, dropped = _read_records(features_dir)
    blocked = [d for d in dropped if d.split("/")[1] != exempt]
    if blocked:
        raise FeatureRenameError(_refusal(blocked))


def _refusal(dropped: list[str] | tuple[str, ...]) -> str:
    return (
        f"refusing to rewrite features/INDEX.json: {', '.join(dropped)} "
        "unreadable or not an object, so the index would drop it. Fix or "
        "restore it, then run `dummyindex context refresh-indexes`"
    )


def _rebuild_index(features_dir: Path, *, write: bool) -> IndexRebuild:
    records, read_warnings, dropped = _read_records(features_dir)
    if dropped and write:
        raise FeatureRenameError(_refusal(dropped))
    index_path = features_dir / "INDEX.json"
    old = _load_index_payload(index_path)
    backfilled, backfill_warnings = _backfill_legacy_metadata(records, old, write=write)
    warnings = (*read_warnings, *backfill_warnings)
    # A feature left out of the index must never go quiet.
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    features = tuple(_feature_from(d, fp) for d, fp in records)

    extras = {
        k: v
        for k, v in (old or {}).items()
        if k not in ("schema_version", "features", "flow_count")
    }
    new: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "features": [_index_entry(f) for f in features],
        "flow_count": sum(len(f.flow_ids) for f in features),
        **extras,
    }

    old_ids = _entry_ids(old)
    new_ids = {f.feature_id for f in features}
    problems = _index_problems(old, index_path.exists(), new_ids)
    changed = new != old
    if changed and write:
        _write_json(index_path, new)
    return IndexRebuild(
        index=new,
        changed=changed,
        added=tuple(sorted(new_ids - old_ids)),
        removed=tuple(sorted(old_ids - new_ids)),
        warnings=warnings,
        backfilled=backfilled,
        problems=problems,
    )


def _index_problems(
    old: dict[str, Any] | None, exists: bool, feature_ids: set[str]
) -> tuple[str, ...]:
    """Duplicate / absent ids and folder mismatches in the INDEX.json on disk."""
    if not feature_ids and old is None:
        return ()
    if old is None:
        return (("INDEX.json is unreadable" if exists else "INDEX.json is missing"),)
    entries = [e for e in (old.get("features") or []) if isinstance(e, dict)]
    ids = [e.get("feature_id") for e in entries]
    problems: list[str] = []
    anonymous = sum(1 for i in ids if not (isinstance(i, str) and i))
    if anonymous:
        noun = "entry" if anonymous == 1 else "entries"
        problems.append(f"{anonymous} {noun} without feature_id")
    for fid, n in sorted(Counter(i for i in ids if isinstance(i, str) and i).items()):
        if n > 1:
            problems.append(f"duplicate feature_id {fid!r} ({n} entries)")
    listed = {i for i in ids if isinstance(i, str)}
    for fid in sorted(feature_ids - listed):
        problems.append(f"no entry for feature {fid!r}")
    for fid in sorted(i for i in listed - feature_ids if i):
        problems.append(f"entry {fid!r} has no feature folder")
    return tuple(problems)


# Before INDEX.json became derived, curated names lived only in the index.
_BACKFILL_KEYS = ("name", "summary", "confidence")


def _backfill_legacy_metadata(
    records: list[tuple[Path, dict[str, Any]]],
    old: dict[str, Any] | None,
    *,
    write: bool,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Copy ``_BACKFILL_KEYS`` the feature.json lacks from the old index entry.

    Never overwrites a key the record has. The donor entry must carry the same
    ``feature_id`` and (when it has one) point at the same folder, so a spliced
    entry cannot lend another feature's name; conflicting duplicates are
    skipped with a warning. Updates ``records`` in place; writes the files only
    when ``write``. Returns ``(backfilled ids, warnings)``.
    """
    by_id: dict[str, list[dict[str, Any]]] = {}
    anonymous = 0
    for entry in (old or {}).get("features") or []:
        if not isinstance(entry, dict):
            continue
        fid = entry.get("feature_id")
        if isinstance(fid, str) and fid:
            by_id.setdefault(fid, []).append(entry)
        else:
            anonymous += 1

    warnings: list[str] = []
    if anonymous:
        warnings.append(
            f"features/INDEX.json: {anonymous} entr{'y' if anonymous == 1 else 'ies'} "
            "without feature_id ignored"
        )
    done: list[str] = []
    for feat_dir, payload in records:
        missing = [k for k in _BACKFILL_KEYS if k not in payload]
        if not missing:
            continue
        donors = [
            e
            for e in by_id.get(feat_dir.name, [])
            if e.get("path") in (None, f"features/{feat_dir.name}/")
        ]
        values: dict[str, Any] = {}
        conflict = False
        for key in missing:
            found = [e[key] for e in donors if key in e]
            if len({json.dumps(v, sort_keys=True) for v in found}) > 1:
                conflict = True
            elif found:
                values[key] = found[0]
        if conflict:
            warnings.append(
                f"features/{feat_dir.name}: old INDEX.json entries disagree on "
                f"{'/'.join(missing)}; not backfilled"
            )
            continue
        # A donor value equal to the derived default is not curated: skipping it
        # keeps the migration one-time instead of copying our own output back.
        defaults = {"name": feat_dir.name, "confidence": ConfidenceLevel.EXTRACTED}
        values = {
            k: v for k, v in values.items() if v is not None and v != defaults.get(k)
        }
        if not values:
            continue
        payload.update(values)
        if write:
            _write_json(feat_dir / "feature.json", payload)
        done.append(feat_dir.name)
    return tuple(done), tuple(warnings)


def _index_entry(f: Feature) -> dict[str, Any]:
    """One INDEX.json row, same shape as ``builder._write_all`` writes."""
    return {
        "feature_id": f.feature_id,
        "kind": f.kind,
        "name": f.name,
        "summary": f.summary,
        "member_count": len(f.members),
        "file_count": len(f.files),
        "entry_point_count": len(f.entry_points),
        "flow_count": len(f.flow_ids),
        "confidence": f.confidence,
        "path": f"features/{f.feature_id}/",
    }


def _load_index_payload(path: Path) -> dict[str, Any] | None:
    """The current INDEX.json as a dict, or None when absent or unparseable."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _entry_ids(payload: dict[str, Any] | None) -> set[str]:
    entries = (payload or {}).get("features") or []
    return {
        e["feature_id"]
        for e in entries
        if isinstance(e, dict) and isinstance(e.get("feature_id"), str)
    }


def refresh_features_index_md(features_dir: Path) -> Path:
    """Rebuild ``<features_dir>/INDEX.md`` from INDEX.json, re-derived first.

    INDEX.json is rebuilt from the ``feature.json`` files before rendering, so
    `refresh-indexes` repairs a spliced index and creates a missing one. Raises
    ``FileNotFoundError`` when there is no INDEX.json and no feature record to
    build it from (no scaffolding to refresh).
    """
    index_json_path = features_dir / "INDEX.json"
    if not index_json_path.exists() and not any(features_dir.glob("*/feature.json")):
        raise FileNotFoundError(index_json_path)
    payload = _rebuild_index(features_dir, write=True).index
    out_path = features_dir / "INDEX.md"
    _write_text(out_path, _index_md_from_index_json(payload))
    return out_path


def rebuild_features_graph(features_dir: Path) -> tuple[Path, Path]:
    """Regenerate ``graph.json`` + ``graph.html`` from disk.

    Re-seeds the scan from ``features/<id>/feature.json`` + ``flows/*.json``
    without a re-ingest that would clobber enriched names and summaries; a
    model-authored scan already on disk is kept. Also refreshes ownership.
    Raises ``FileNotFoundError`` if ``features_dir`` doesn't exist.
    """
    if not features_dir.is_dir():
        raise FileNotFoundError(features_dir)

    features: list[Feature] = []
    flows: list[Flow] = []

    for feat_dir in sorted(p for p in features_dir.iterdir() if p.is_dir()):
        feature_json = feat_dir / "feature.json"
        if not feature_json.exists():
            continue
        try:
            fp = json.loads(feature_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue  # `rebuild_index` already warned about this record
        features.append(
            Feature(
                feature_id=fp.get("feature_id", feat_dir.name),
                kind=fp.get("kind", "community"),
                name=fp.get("name", feat_dir.name),
                summary=fp.get("summary"),
                members=tuple(fp.get("members", [])),
                files=tuple(fp.get("files", [])),
                entry_points=tuple(fp.get("entry_points", [])),
                flow_ids=tuple(fp.get("flow_ids", [])),
                confidence=fp.get("confidence", ConfidenceLevel.EXTRACTED),
            )
        )
        flows_dir = feat_dir / "flows"
        if not flows_dir.is_dir():
            continue
        for flow_path in sorted(flows_dir.glob("*.json")):
            fl = json.loads(flow_path.read_text(encoding="utf-8"))
            steps = tuple(
                FlowStep(
                    depth=int(s.get("depth", 0)),
                    node_id=s.get("node_id", ""),
                    label=s.get("label", ""),
                    path=s.get("path"),
                    range=s.get("range"),
                )
                for s in fl.get("steps", [])
            )
            flows.append(
                Flow(
                    flow_id=fl.get("flow_id", flow_path.stem),
                    feature_id=fl.get(
                        "feature_id", fp.get("feature_id", feat_dir.name)
                    ),
                    entry_point=fl.get("entry_point", ""),
                    entry_point_label=fl.get("entry_point_label", ""),
                    entry_point_path=fl.get("entry_point_path"),
                    steps=steps,
                    files=tuple(fl.get("files", [])),
                    confidence=fl.get("confidence", ConfidenceLevel.EXTRACTED),
                )
            )

    graph_json_path = features_dir / "graph.json"
    graph_html_path = features_dir / "graph.html"

    # A curated scan is the one thing in `.context/` that re-extraction can
    # never reproduce, so it outranks the seed: regenerate only what was
    # generated. Same contract that keeps an enriched `spec.md` safe.
    scan = _curated_scan(graph_json_path)
    if scan is None:
        scan = _graph_view(
            tuple(features),
            tuple(flows),
            project_name=_project_name(features_dir.parent),
            links=_load_call_links(features_dir / "symbol-graph.json"),
            # Same on-disk shortlist the scaffolder consumed, so the two
            # regeneration paths stay byte-identical.
            rank=load_seed_rank(features_dir),
        )

    _write_json(graph_json_path, scan)
    _write_text(graph_html_path, render_viewer_html(scan, features_dir=features_dir))
    from dummyindex.context.build.coverage import refresh_ownership

    refresh_ownership(features_dir.parent)
    return graph_json_path, graph_html_path


def _load_call_links(path: Path) -> tuple[dict[str, Any], ...]:
    """Read the symbol graph's edge list, or an empty tuple if it isn't there.

    The seed needs this to connect features whose flows were all discarded.
    The storage reader handles legacy files and bounded shards. A missing or
    unreadable artifact means a sparser seed — never a failed refresh.
    """
    if not path.is_file():
        return ()
    try:
        payload = read_graph_payload(path)
    except (OSError, ValueError):
        return ()
    if not isinstance(payload, dict):
        return ()
    links = payload.get("links") or payload.get("edges") or ()
    return tuple(link for link in links if isinstance(link, dict))


def _curated_scan(path: Path) -> dict[str, Any] | None:
    """Return the on-disk scan iff a model authored it, else ``None``.

    Keyed on `confidence` alone, not validity: a curated scan that breaks a
    cap needs `dummyindex context scan-check` and a fix, never deletion.
    Unreadable JSON, a legacy v1 graph (no `confidence`) or a non-object
    payload are generated artifacts and fall through to regeneration.
    """
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    if payload.get("confidence") != ConfidenceLevel.INFERRED:
        return None
    return payload


def _load_symbols_map(path: Path) -> dict[str, dict[str, Any]] | None:
    """Read `map/symbols.json` into a `{symbol_id: payload}` dict, or None if missing.

    Tolerates an absent file (older, pre-symbols-map `.context/` layouts).
    """
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    out: dict[str, dict[str, Any]] = {}
    for s in payload.get("symbols", []) or []:
        if not isinstance(s, dict):
            continue
        sid = s.get("symbol_id") or s.get("id") or s.get("node_id")
        if not sid:
            continue
        out[sid] = s
    return out


# --- INDEX.md rendering


def _index_md_from_index_json(payload: dict[str, Any]) -> str:
    """Re-render features/INDEX.md from the canonical features/INDEX.json.

    Used by the refresh and the rename/merge/remove ops so the human index
    never lags the machine one. Falls back to the feature_id when a real
    `name` hasn't been written yet.
    """
    features = payload.get("features", []) or []
    flow_count = int(payload.get("flow_count", 0) or 0)
    lines = [
        "# Features",
        "",
        f"_{len(features)} feature(s), {flow_count} flow(s). The `/dummyindex` "
        "skill on Claude or `$dummyindex` on Codex names, regroups, and "
        "summarizes — stub names are still "
        "`community-N` until enriched._",
        "",
        "| Feature | Members | Files | Entry points | Flows | Confidence |",
        "|---|---|---|---|---|---|",
    ]
    for entry in features:
        name = entry.get("name") or entry.get("feature_id")
        fid = entry.get("feature_id")
        lines.append(
            f"| [`{name}`](./{fid}/) | {entry.get('member_count', 0)} | "
            f"{entry.get('file_count', 0)} | "
            f"{entry.get('entry_point_count', 0)} | "
            f"{entry.get('flow_count', 0)} | "
            f"{entry.get('confidence', 'EXTRACTED')} |"
        )
    lines.append("")
    return "\n".join(lines) + "\n"
