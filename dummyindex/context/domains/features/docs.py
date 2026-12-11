"""Per-feature docs.md generation from the source-docs catalog.

`docs.md` is derived, never hand-kept: a pure function of the feature's
`feature.json`, the catalog and `map/symbols.json`. `regenerate_feature_docs`
rewrites it (current feature name, live docs only) and deletes it when no match
remains; `_write_feature_docs` is the scaffold-time entry. Docs are stored as
relative pointers; the catalog's confidence + broken-ref signals remain the
authoritative staleness source.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePath
from typing import TYPE_CHECKING

from dummyindex.context.enums import DOC_CONFIDENCE_ORDER

from .constants import _FEATURE_DOCS_TOP_N
from .helpers import _indexed_root, _primary_reason_kind, _write_text
from .models import Feature

_REASON_RANK: dict[str, int] = {
    "path": 0,  # path match is the strongest signal
    "symbol": 1,
    "title": 2,
}

# Names that say nothing about a feature when a doc mentions them: file nodes
# (`models.py`) and dunders. Names shared by several features are dropped too.
_FILE_SUFFIXES = frozenset(
    "py pyi js jsx ts tsx json md toml yaml yml sh go rs java c h cpp cs rb php "
    "html css txt".split()
)

if TYPE_CHECKING:
    from dummyindex.context.domains.source_docs import DocCatalog, DocEntry


@dataclass(frozen=True)
class DocsRegen:
    """Relative paths ``regenerate_feature_docs`` wrote (changed) or removed."""

    written: tuple[str, ...]
    removed: tuple[str, ...]


def regenerate_feature_docs(
    context_dir: Path,
    *,
    only: Iterable[str] | None = None,
    write: bool = True,
) -> DocsRegen:
    """Rebuild ``features/<id>/docs.md`` from disk for every feature (or ``only``).

    Names come from the current ``feature.json``. A feature with no matching doc
    (or no catalog) loses its ``docs.md``. Unchanged files are left alone;
    ``write=False`` only reports. Lock-free: callers hold ``context_write_lock``.
    """
    from dummyindex.context.domains.source_docs import read_catalog

    from .indexes import _load_symbols_map, load_features

    features_dir = context_dir / "features"
    features, _ = load_features(features_dir)
    wanted = None if only is None else set(only)
    targets = tuple(f for f in features if wanted is None or f.feature_id in wanted)

    symbols = _load_symbols_map(context_dir / "map" / "symbols.json") or {}
    node_by_id = {
        sid: {"label": payload.get("name", sid), "source_file": payload.get("path")}
        for sid, payload in symbols.items()
    }
    bodies = _plan_feature_docs(
        targets,
        features,
        read_catalog(context_dir),
        node_by_id,
        _indexed_root(context_dir),
    )
    written, removed = _apply_docs(features_dir, bodies, write=write)
    return DocsRegen(written=written, removed=removed)


def _write_feature_docs(
    features_dir: Path,
    features: tuple[Feature, ...],
    catalog: DocCatalog,
    node_by_id: dict[str, dict],
) -> tuple[str, ...]:
    """Write ``features/<id>/docs.md`` pointing at catalog entries that
    overlap with each feature's files or symbol names.

    A doc matches on a feature file path or a member symbol name in its text
    (strong), or the feature id/name in its title (weaker, useful before
    enrichment). Entries are links, never copied content, so confidence and
    broken-refs stay in the catalog. Returns the written relative paths.
    """
    repo_root = _indexed_root(features_dir.parent)
    bodies = _plan_feature_docs(features, features, catalog, node_by_id, repo_root)
    written, _ = _apply_docs(features_dir, bodies, write=True)
    return written


def _plan_feature_docs(
    features: tuple[Feature, ...],
    universe: tuple[Feature, ...],
    catalog: DocCatalog | None,
    node_by_id: dict[str, dict],
    repo_root: Path,
) -> dict[str, str | None]:
    """``{feature_id: docs.md body or None}``; ``None`` means no file belongs.

    ``universe`` is every feature: a symbol name used by more than one of them
    (``run``, ``to_dict``) links nothing to any single feature.
    """
    if catalog is None:
        return {f.feature_id: None for f in features}

    # The catalog's ``abs_path`` is machine-specific (it can name another
    # worktree), so an in-repo doc is found by its repo-relative path first.
    # A doc the catalog lists but the disk lost would only make a dead link.
    on_disk = {d.path: _doc_file(d, repo_root) for d in catalog.docs}
    live_docs = [d for d in catalog.docs if on_disk[d.path].is_file()]
    # Pull each doc's text once so we don't re-read for every feature.
    doc_texts: dict[str, str] = {}
    for d in live_docs:
        file = on_disk[d.path]
        try:
            doc_texts[d.path] = (
                file.read_text(encoding="utf-8", errors="ignore")
                if file.suffix.lower()
                in (".md", ".mdx", ".rst", ".txt", ".html", ".htm")
                else ""
            )
        except OSError:
            doc_texts[d.path] = ""

    shared = {
        name
        for name, n in Counter(
            name for f in universe for name in _member_names(f, node_by_id)
        ).items()
        if n > 1
    }

    bodies: dict[str, str | None] = {}
    for feat in features:
        member_names = _member_names(feat, node_by_id) - shared
        files_set = set(feat.files)

        matches: list[tuple[str, DocEntry, str]] = []
        for d in live_docs:
            reasons = _doc_matches_feature(
                d, doc_texts.get(d.path, ""), files_set, member_names, feat
            )
            if reasons:
                matches.append((d.path, d, reasons))

        bodies[feat.feature_id] = (
            _render_feature_docs_md(feat, matches) if matches else None
        )
    return bodies


def _doc_file(doc: DocEntry, repo_root: Path) -> Path:
    """Where ``doc`` lives now: repo path first, ``abs_path`` as the fallback."""
    if not doc.is_external and (repo_root / doc.path).is_file():
        return repo_root / doc.path
    return Path(doc.abs_path)


def _member_names(feat: Feature, node_by_id: dict[str, dict]) -> set[str]:
    """Member symbol names — from the graph nodes so we get the actual
    identifiers, not just node IDs (which are opaque hashes)."""
    names: set[str] = set()
    for member_id in feat.members:
        label = node_by_id.get(member_id, {}).get("label")
        if isinstance(label, str) and label:
            clean = label.rstrip("()").lstrip(".")
            if clean:
                names.add(clean)
    return names


def _apply_docs(
    features_dir: Path, bodies: dict[str, str | None], *, write: bool
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Write changed bodies and delete the ``docs.md`` of body-less features."""
    written: list[str] = []
    removed: list[str] = []
    for feature_id, body in sorted(bodies.items()):
        feat_dir = features_dir / feature_id
        if not feat_dir.is_dir():
            continue
        target = feat_dir / "docs.md"
        rel = f"features/{feature_id}/docs.md"
        if body is None:
            if target.is_file():
                removed.append(rel)
                if write:
                    target.unlink()
            continue
        try:
            if target.read_text(encoding="utf-8") == body:
                continue
        except OSError:
            pass
        written.append(rel)
        if write:
            _write_text(target, body)
    return tuple(written), tuple(removed)


def _is_generic_symbol(name: str) -> bool:
    """Dunders and file names (``models.py``) carry no feature signal."""
    if name.startswith("__") and name.endswith("__"):
        return True
    return PurePath(name).suffix.lstrip(".").lower() in _FILE_SUFFIXES


def _doc_matches_feature(
    doc: DocEntry,
    text: str,
    feature_files: set[str],
    feature_symbols: set[str],
    feat: Feature,
) -> str:
    """Return a short reason string when ``doc`` matches the feature.

    Empty string means "no match". The reason is rendered into the
    feature's ``docs.md`` so a reader can see *why* dummyindex linked
    this doc here without re-deriving it.
    """
    reasons: list[str] = []

    # Whole-feature-id substring match in title — strong signal before
    # enrichment renames the feature.
    if doc.title and (
        feat.feature_id in doc.title.lower() or feat.name.lower() in doc.title.lower()
    ):
        reasons.append("title")

    if text:
        # Plain substring path match; re-checked (the catalog already found
        # these) so docs.md can cite the matching file.
        for fp in sorted(feature_files):
            if fp in text:
                reasons.append(f"path:{fp}")
                break
        for sym in sorted(feature_symbols):
            if _is_generic_symbol(sym):
                continue
            # Backticked mentions only, closed by a backtick or a call paren:
            # `run` must not match `runner`, nor prose.
            if f"`{sym}`" in text or f"`{sym}(" in text:
                reasons.append(f"symbol:{sym}")
                break

    return ", ".join(reasons)


# Lists are capped (`_FEATURE_DOCS_TOP_N`): doc-heavy repos would otherwise
# produce huge docs.md files and an unpredictable council prompt budget.
def _render_feature_docs_md(
    feat: Feature,
    matches: list[tuple[str, DocEntry, str]],
) -> str:
    """Render ``features/<id>/docs.md`` as a pointer list, not a content copy.

    Sort by (confidence, reason rank, path) so the most useful matches
    land at the top. Cap at ``_FEATURE_DOCS_TOP_N`` and surface the
    overflow count with a pointer back to the catalog.
    """
    matches_sorted = sorted(
        matches,
        key=lambda m: (
            DOC_CONFIDENCE_ORDER.get(m[1].confidence, 3),
            _REASON_RANK.get(_primary_reason_kind(m[2]), 99),
            m[0],
        ),
    )

    shown = matches_sorted[:_FEATURE_DOCS_TOP_N]
    overflow = len(matches_sorted) - len(shown)

    lines: list[str] = [
        f"# Existing docs that touch `{feat.name}`",
        "",
        (
            "_Pointer list — the canonical entries (with confidence + "
            "broken-references) live in `../../source-docs/INDEX.md`. "
            "**Treat doc claims as hypotheses; verify against "
            "`feature.json` + `../../map/symbols.json` before quoting.**_"
        ),
        "",
    ]
    for path, doc, reason in shown:
        title = f" — {doc.title}" if doc.title else ""
        # `.context/features/<id>/docs.md` is 3 levels below the repo root, so
        # repo-relative catalog paths need three "../" hops; external docs
        # keep their absolute path (no relative anchor).
        target = doc.abs_path if doc.is_external else f"../../../{path}"
        lines.append(
            f"- [`{path}`]({target}) "
            f"(**{doc.confidence}**{title}) "
            f"_matched on:_ `{reason}`"
        )
        if doc.broken_refs:
            preview = list(doc.broken_refs[:3])
            extra = max(0, len(doc.broken_refs) - len(preview))
            tail = "" if not extra else f", … +{extra} more"
            lines.append(
                f"  - ⚠ broken refs: {', '.join('`' + r + '`' for r in preview)}{tail}"
            )
    if overflow > 0:
        lines.append("")
        lines.append(
            f"_… +{overflow} more in [`../../source-docs/INDEX.md`]"
            f"(../../source-docs/INDEX.md)._"
        )
    lines.append("")
    return "\n".join(lines) + "\n"
