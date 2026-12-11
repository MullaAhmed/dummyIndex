"""`dummyindex context rebuild` — re-run the backbone (use --changed for incremental)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from .common import (
    parse_path_and_root,
    pull_repeatable_flag,
    resolve_context_root,
    resolve_doc_paths,
)

if TYPE_CHECKING:
    from dummyindex.context.build.incremental import IncrementalResult
    from dummyindex.context.build.upgrade import LayoutMigration


def _fold_legacy_claude_md(out_root: Path) -> None:
    """Fold a legacy root CLAUDE.md after a successful rebuild.

    Guarded by :func:`has_foldable_legacy_claude_md`, so this never creates
    Claude guidance and never touches an active Codex instruction file.
    Warn-and-continue: a failed fold never fails a rebuild that already
    succeeded.
    """
    from .migrate import has_foldable_legacy_claude_md, migrate_claude_md_location

    if not has_foldable_legacy_claude_md(out_root):
        return
    try:
        migrate_claude_md_location(out_root)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"warning: legacy CLAUDE.md fold skipped ({exc})", file=sys.stderr)


def run(args: list[str]) -> int:
    from dummyindex.context.build.scope import BuildScopeError

    try:
        return _run(args)
    except BuildScopeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def _run(args: list[str]) -> int:
    scope, explicit_root, rest = parse_path_and_root(args)
    doc_values, rest = pull_repeatable_flag(rest, "docs")
    changed_only = "--changed" in rest
    full = "--full" in rest
    rest = [a for a in rest if a not in ("--changed", "--full")]
    if rest:
        print(f"error: unknown argument(s) for `rebuild`: {rest}", file=sys.stderr)
        return 2

    out_root = resolve_context_root(scope, explicit_root=explicit_root)
    extra_doc_roots = resolve_doc_paths(doc_values, base=Path.cwd())

    try:
        from importlib.metadata import version

        di_version = version("dummyindex")
    except Exception:
        di_version = "unknown"

    if full:
        print(
            "warning: --full forces a full re-cluster. This DISCARDS any "
            "curated feature taxonomy and LLM enrichment (renamed features, "
            "INFERRED specs, enriched tree abstracts) and replaces them with "
            "fresh deterministic community-N stubs.",
            file=sys.stderr,
        )

    if changed_only:
        from dummyindex.context.build.incremental import rebuild_changed

        result = rebuild_changed(
            out_root,
            dummyindex_version=di_version,
            extra_doc_roots=extra_doc_roots,
            full=full,
        )
        if result.skipped:
            print("context rebuild: no source files changed; .context/ unchanged.")
            _fold_legacy_claude_md(out_root)
            return 0
        if result.preserved_enriched:
            _print_enriched_summary(result)
            _print_stamp_held(result, di_version)
            _fold_legacy_claude_md(out_root)
            return 0
        ch = result.changes
        print(
            f"context rebuild: {len(ch.added)} added, {len(ch.modified)} modified, "
            f"{len(ch.removed)} removed → rebuilt {result.build_result.context_dir}"
            if result.build_result
            else "rebuild ran"
        )
        if result.build_result is not None:
            _print_migration(result.build_result.migration)
            _print_template_notes(
                result.build_result.needs_rewrite, result.build_result.replaced
            )
        _print_stamp_held(result, di_version)
        _fold_legacy_claude_md(out_root)
        return 0

    # Bare `rebuild` is a full re-cluster, which on a curated index DISCARDS the
    # council taxonomy + enrichment, so REFUSE rather than auto-route (scripts and
    # hooks may expect a cheap refresh). `--full` is the explicit escape hatch;
    # `--changed` is the non-destructive path.
    if not full:
        from dummyindex.context.build import is_enriched_index

        if is_enriched_index(out_root / ".context"):
            print(
                "error: curated index detected — refusing a full re-cluster. "
                "Pass --full to discard the curated taxonomy + enrichment, or "
                "--changed to refresh deterministic artefacts non-destructively.",
                file=sys.stderr,
            )
            return 2

    from dummyindex.context.build.runner import build_all

    result = build_all(
        scope,
        out_root=out_root,
        dummyindex_version=di_version,
        extra_doc_roots=extra_doc_roots,
    )
    print(f"context rebuild: wrote {len(result.written)} files to {result.context_dir}")
    print(f"  files: {result.file_count}  symbols: {result.symbol_count}")
    _print_migration(result.migration)
    _print_template_notes(result.needs_rewrite, result.replaced)
    _fold_legacy_claude_md(out_root)
    return 0


def _print_migration(
    migration: LayoutMigration, failed: tuple[tuple[str, str], ...] = ()
) -> None:
    """Print the context-layout migration + required-artefact failures."""
    from dummyindex.context.build.upgrade import format_migration_report

    for line in format_migration_report(migration, failed, prefix="  "):
        print(line)


def _print_template_notes(needs: tuple[str, ...], replaced: tuple[str, ...]) -> None:
    for note in needs:
        print(f"  needs rewrite: {note}")
    for line in replaced:
        print(f"  {line}")


def _print_stamp_held(result: IncrementalResult, di_version: str) -> None:
    if result.stamp_held:
        print(
            f"  version stamp held back: .context/ is older than CLI {di_version}; "
            "run `dummyindex context upgrade` to finish the upgrade."
        )


def _print_enriched_summary(result: IncrementalResult) -> None:
    """Report the non-destructive enriched-index refresh + reconcile drift."""
    refresh = result.refresh_result
    written = len(refresh.written) if refresh is not None else 0
    print(
        f"context rebuild: enriched index preserved; refreshed {written} "
        "deterministic artefact(s) (no re-cluster)."
    )
    if refresh is not None:
        _print_migration(refresh.migration, refresh.failed)
        _print_template_notes(refresh.needs_rewrite, refresh.replaced)
    if result.index_desync:
        print(
            "  warning: features/INDEX.json does not list the curated feature "
            "dirs on disk — index desync (INDEX.json was likely clobbered while "
            "the curated dirs survived). Restore features/INDEX.json from git "
            "(`git checkout -- .context/features/INDEX.json`); as a destructive "
            "last resort `dummyindex context rebuild --full` regenerates it from "
            "scratch (discards curation)."
        )
    report = result.reconcile
    if report is not None and report.has_drift:
        if report.drifted_features:
            print(f"  drifted features: {', '.join(report.drifted_features)}")
        if report.removed_files:
            print(f"  removed files:    {', '.join(report.removed_files)}")
        if report.unassigned_new_files:
            print(f"  unassigned new files: {', '.join(report.unassigned_new_files)}")
        if report.awaiting_enrichment:
            print(f"  awaiting enrichment:  {', '.join(report.awaiting_enrichment)}")
        print(
            "  enriched index preserved; invoke `/dummyindex --recouncil` "
            "(Claude) or `$dummyindex --recouncil` (Codex) to reconcile "
            "enrichment for the drift above."
        )
    else:
        print("  no feature drift detected.")
