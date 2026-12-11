"""`dummyindex context reconcile` / `reconcile-stamp` — the commit-anchored update.

``reconcile`` is **read-only**: it diffs ``meta.indexed_commit`` against HEAD + the
working tree and prints (or ``--json`` emits) drifted features, removed files,
unassigned new files, unreadable feature records and features awaiting enrichment.
``reconcile-stamp --feature ID`` verifies one feature and records its basis. A bare
``reconcile-stamp`` is the **write boundary**: it advances the anchor to HEAD and
refuses (exit 1) while any feature is drifted, any file is unassigned, any feature
awaits enrichment or any record is unreadable, unless ``--force``.
"""

from __future__ import annotations

import json
import sys
from typing import TYPE_CHECKING, TextIO

from .common import parse_kv_flags, parse_path_and_root, resolve_context_root

if TYPE_CHECKING:
    from pathlib import Path

    from dummyindex.context.build.reconcile import (
        ReconcileReport,
        StampResult,
        VerifyResult,
    )
    from dummyindex.context.domains.config import CouncilMode


def run(args: list[str]) -> int:
    scope, explicit_root, rest = parse_path_and_root(args)
    want_json = "--json" in rest
    rest = [a for a in rest if a != "--json"]
    # `--depth light|standard|deep` is a one-run council-effort override for the
    # reconcile procedure this report hands off to. It is never written to
    # config; `parse_kv_flags` recognises it via the shared value-flag alphabet.
    parsed, rest = parse_kv_flags(rest, allowed={"--depth"})
    if rest:
        print(f"error: unknown argument(s) for `reconcile`: {rest}", file=sys.stderr)
        return 2

    out_root = resolve_context_root(scope, explicit_root=explicit_root)
    context_dir = out_root / ".context"
    if not context_dir.is_dir():
        print(
            f"error: {context_dir} not found. Run `dummyindex ingest` first.",
            file=sys.stderr,
        )
        return 2

    from dummyindex.context.domains.config import (
        ConfigError,
        CouncilMode,
        DepthCommand,
        resolve_depth,
    )

    depth = parsed.get("depth")
    if depth is not None and depth not in {m.value for m in CouncilMode}:
        print(
            f"error: --depth must be light|standard|deep, got {depth!r}",
            file=sys.stderr,
        )
        return 2
    try:
        mode = resolve_depth(context_dir, DepthCommand.RECONCILE, depth)
    except ConfigError as exc:
        # Flag validated above, so this means a malformed config.json — surface it.
        print(f"error: {exc}", file=sys.stderr)
        return 2

    from dummyindex.context.build.reconcile import compute_reconcile_report

    report = compute_reconcile_report(context_dir, out_root)
    if want_json:
        print(json.dumps(_report_to_dict(report), indent=2))
        return 0
    _print_report(report, mode)
    return 0


def run_stamp(args: list[str]) -> int:
    scope, explicit_root, rest = parse_path_and_root(args)
    force = "--force" in rest
    rest = [a for a in rest if a != "--force"]
    # --heal-orphaned is the explicit opt-in to auto-heal an orphaned anchor
    # (rebase/squash/never-fetched): instead of refusing, the stamp re-baselines
    # at HEAD with a loud warning. Without the flag the default refusal is
    # unchanged — scripted callers must ask for the semantics change.
    heal_orphaned = "--heal-orphaned" in rest
    rest = [a for a in rest if a != "--heal-orphaned"]
    to_commit, rest = _pull_to_flag(rest)
    feature_values, rest = parse_kv_flags(rest, allowed={"--feature"})
    if rest:
        print(
            f"error: unknown argument(s) for `reconcile-stamp`: {rest}",
            file=sys.stderr,
        )
        return 2
    feature_id = feature_values.get("feature")
    if feature_id is not None and (force or heal_orphaned or to_commit is not None):
        print(
            "error: --feature cannot be combined with --force, --to or --heal-orphaned",
            file=sys.stderr,
        )
        return 2

    out_root = resolve_context_root(scope, explicit_root=explicit_root)
    context_dir = out_root / ".context"
    if not context_dir.is_dir():
        print(
            f"error: {context_dir} not found. Run `dummyindex ingest` first.",
            file=sys.stderr,
        )
        return 2

    if feature_id is not None:
        return _run_feature_verify(context_dir, out_root, feature_id)

    from dummyindex.context.build.reconcile import stamp_reconciled

    try:
        result = stamp_reconciled(
            context_dir, out_root, force=force, to_commit=to_commit
        )
    except TimeoutError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if (
        result.refused
        and result.report.anchor_broken
        and heal_orphaned
        and to_commit is None
    ):
        # Opt-in heal (spec Q1 ruling): re-baseline the orphaned anchor at HEAD.
        # Only the orphan is healed — un-reconciled blockers still refuse below,
        # so the flag never papers over real work.
        from dummyindex.context.build.git_delta import head_commit

        head = head_commit(out_root)
        if head is not None:
            anchor = result.report.indexed_commit or "?"
            print(
                f"warning: --heal-orphaned: anchor {anchor[:12]} is unknown to "
                "this repo (history was rewritten by a rebase/squash, or it "
                f"was never fetched) — re-baselining at HEAD {head[:12]}. "
                "Drift between the old anchor and this point will NOT "
                "re-report; review it before relying on a clean reconcile.",
            )
            try:
                result = stamp_reconciled(
                    context_dir, out_root, force=force, to_commit=head
                )
            except TimeoutError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 1

    if result.invalid_to:
        print(
            f"error: --to {to_commit!r} is not a commit in this repo; nothing "
            "stamped. Pass a sha that exists here (e.g. the last genuinely "
            "reconciled commit).",
            file=sys.stderr,
        )
        return 2

    if result.refused:
        return _render_stamp_refusal(result)

    if result.write_error is not None:
        print(
            f"error: stamp write failed ({result.write_error}); the anchor did not move.",
            file=sys.stderr,
        )
        return 1

    if result.off_git:
        # A successful no-op (exit 0) → informational, so stdout per §12.
        print(
            "context reconcile-stamp: not a git repo (or unborn HEAD); no "
            "commit to anchor. The index falls back to hash-manifest drift "
            "detection — nothing to stamp."
        )
        return 0

    if result.stamped_commit is None:
        newer = _newer_schema_error(context_dir)
        if newer is not None:
            print(
                "error: meta.json was written by a newer dummyindex — upgrade "
                f"dummyindex ({newer})",
                file=sys.stderr,
            )
            return 1
        print(
            "error: no readable meta.json to stamp. Run `dummyindex ingest` first.",
            file=sys.stderr,
        )
        return 1

    print(f"context reconcile-stamp: anchor advanced to {result.stamped_commit[:12]}")
    if result.bootstrapped:
        print(
            "  NOTE: started commit-anchored tracking at this commit. Staleness "
            "predating this point will NOT appear in commit-anchored signals — "
            "review the SessionStart drift report for any pre-existing stale "
            "features."
        )
    if force and (
        result.report.unassigned_new_files or result.report.awaiting_enrichment
    ):
        print(
            "  WARNING: --force advanced the anchor past un-reconciled work, "
            "but did NOT resolve it. Committed files now sit BEHIND the new "
            "anchor and will not re-report; only UNTRACKED files and "
            "`.pending-enrichment` markers persist and WILL re-report next "
            "reconcile until you place/enrich them (or add a matching glob to "
            "`reconcile_exclude` in .context/config.json to stop tracking "
            "repo-specific noise):",
        )
        _print_blockers(result.report, stream=sys.stdout)
    if result.dirty_source:
        print(
            "  WARNING: uncommitted source changes remain outside .context/. "
            "Since the anchor is now HEAD, that source will re-surface as "
            "drift next reconcile — commit it to settle.",
        )
    return 0


def _run_feature_verify(context_dir: Path, root: Path, feature_id: str) -> int:
    """`reconcile-stamp --feature ID`: record one feature's basis after its docs changed."""
    from dummyindex.context.build.reconcile import verify_feature

    try:
        result = verify_feature(context_dir, root, feature_id)
    except TimeoutError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return _render_verify(result)


def _render_verify(result: VerifyResult) -> int:
    from dummyindex.context.build.reconcile import VerifyStatus

    fid = result.feature_id
    if result.warning:
        print(f"warning: {result.warning}", file=sys.stderr)
    if result.status is VerifyStatus.VERIFIED:
        print(
            f"context reconcile-stamp: feature {fid} verified (basis recorded). Run "
            "`dummyindex context reconcile-stamp` to advance the anchor when no "
            "feature is drifted."
        )
        return 0
    if result.status is VerifyStatus.ALREADY_CLEAN:
        print(
            f"context reconcile-stamp: feature {fid} already matches its basis; "
            "nothing to verify."
        )
        return 0
    if result.status is VerifyStatus.UNKNOWN_FEATURE:
        print(f"error: unknown feature '{fid}'", file=sys.stderr)
        return 2
    if result.status is VerifyStatus.UNREADABLE_RECORD:
        print(
            f"error: .context/features/{fid}/feature.json is unreadable "
            f"({result.error}). Repair the file, then retry.",
            file=sys.stderr,
        )
        return 2
    if result.status is VerifyStatus.AWAITING_ENRICHMENT:
        print(
            f"context reconcile-stamp: REFUSED — feature {fid} awaits enrichment. "
            f"Enrich it, run `dummyindex context mark-enriched --feature {fid}`, "
            "then retry.",
            file=sys.stderr,
        )
        return 1
    if result.status is VerifyStatus.DOCS_UNCHANGED:
        changed = ", ".join(result.drifted_paths)
        print(
            f"context reconcile-stamp: REFUSED — the docs of feature {fid} did not "
            "change since its last verification (first verification: no spec.md, "
            "plan.md or concerns.md change with or after the last source change), "
            "but these files changed: "
            f"{changed}. Update its docs (`/dummyindex --recouncil {fid}`), or, if no "
            "doc update is needed, run `dummyindex context drift-ack --feature "
            f'{fid} --path <file> --reason "<why>"` for each of these files. Then retry.',
            file=sys.stderr,
        )
        return 1
    print(f"error: basis write failed: {result.error}", file=sys.stderr)
    return 1


_NEWER_SCHEMA_MARKER = "newer than this dummyindex build"


def _newer_schema_error(context_dir: Path) -> str | None:
    """``read_meta``'s message when ``meta.json`` exists but has a newer schema.

    ``None`` for a missing, unreadable or corrupt meta — those keep the
    "Run `dummyindex ingest` first" advice; only a newer-schema refusal means
    the fix is upgrading dummyindex instead.
    """
    meta_path = context_dir / "meta.json"
    if not meta_path.is_file():
        return None
    from dummyindex.context.build.meta import read_meta

    try:
        read_meta(meta_path)
    except ValueError as exc:
        message = str(exc)
        return message if _NEWER_SCHEMA_MARKER in message else None
    except OSError:
        return None
    return None


def _pull_to_flag(rest: list[str]) -> tuple[str | None, list[str]]:
    """Pull a ``--to <sha>`` / ``--to=<sha>`` re-baseline target out of ``rest``."""
    out: list[str] = []
    to_commit: str | None = None
    i = 0
    while i < len(rest):
        a = rest[i]
        if a == "--to" and i + 1 < len(rest):
            to_commit = rest[i + 1]
            i += 2
        elif a.startswith("--to="):
            to_commit = a.split("=", 1)[1]
            i += 1
        else:
            out.append(a)
            i += 1
    return to_commit, out


def _render_stamp_refusal(result: StampResult) -> int:
    """Print the stamp-refusal guidance to stderr and return exit 1.

    Names the resolving verb per blocker category (so an agent that's stuck
    isn't left guessing), and treats an orphaned anchor as its own remedy
    (re-baseline with ``--to``), not a generic "place/enrich" instruction.
    """
    if result.report.anchor_broken:
        anchor = result.report.indexed_commit or "?"
        print(
            "context reconcile-stamp: REFUSED — the recorded anchor "
            f"{anchor[:12]} is unknown to this repo (history was rewritten by a "
            "rebase/squash, this is a shallow clone, or it was never fetched). "
            "Advancing blindly to HEAD "
            "would paper over the rewrite. Re-baseline with `dummyindex context "
            "reconcile-stamp --to <commit>` at the last genuinely-reconciled "
            "commit, or pass --force to anchor at HEAD anyway.",
            file=sys.stderr,
        )
        return 1

    print(
        "context reconcile-stamp: REFUSED — un-reconciled work remains "
        "(advancing the anchor would silently forget it):",
        file=sys.stderr,
    )
    _print_blockers(result.report, stream=sys.stderr)
    if result.report.unassigned_new_files:
        print(
            "  → place unassigned files: `dummyindex context assign-files` "
            "(to an existing feature) or `scaffold-feature` (for a new one).",
            file=sys.stderr,
        )
    if result.report.awaiting_enrichment:
        print(
            "  → finish awaiting features: enrich each, then `dummyindex "
            "context mark-enriched --feature <id>`.",
            file=sys.stderr,
        )
    if result.report.drifted_features:
        print(
            f"  drifted features:     {', '.join(result.report.drifted_features)}",
            file=sys.stderr,
        )
        print(
            "  → verify each: update its docs, then `dummyindex context "
            "reconcile-stamp --feature <id>` (if it refuses with unchanged docs and "
            "no doc update is needed, `drift-ack` as that refusal shows).",
            file=sys.stderr,
        )
    if result.report.unreadable_feature_records:
        print(
            "  unreadable feature records: "
            f"{', '.join(result.report.unreadable_feature_records)}",
            file=sys.stderr,
        )
        print("  → fix or regenerate each feature.json.", file=sys.stderr)
    print(
        "  Then re-run reconcile-stamp, or re-run with --force to anchor anyway.",
        file=sys.stderr,
    )
    return 1


def _report_to_dict(report: ReconcileReport) -> dict[str, object]:
    return {
        "indexed_commit": report.indexed_commit,
        "anchor_status": report.anchor_status.value,
        "anchor_broken": report.anchor_broken,
        "drifted_features": list(report.drifted_features),
        "removed_files": list(report.removed_files),
        "unassigned_new_files": list(report.unassigned_new_files),
        "awaiting_enrichment": list(report.awaiting_enrichment),
        "unreadable_feature_records": list(report.unreadable_feature_records),
        "has_drift": report.has_drift,
    }


def _print_report(report: ReconcileReport, mode: CouncilMode) -> None:
    from dummyindex.context.build.reconcile import AnchorStatus

    if report.indexed_commit is None:
        # Bootstrap path: never the destructive "fresh ingest" advice (that
        # re-clusters and wipes the curated taxonomy). Stamping starts tracking
        # non-destructively. No "in sync" — we can't assess a state with no anchor.
        print(
            "context reconcile: no anchor commit recorded (non-git repo, or an "
            "index built before commit-anchoring). Commit-anchored signals "
            "unavailable. Run `dummyindex context reconcile-stamp` to start "
            "commit-anchored tracking (non-destructive; never re-clusters)."
        )
        return

    print(f"context reconcile: anchor {report.indexed_commit[:12]}")

    if report.anchor_broken:
        # Orphaned anchor: do NOT print "in sync" — drift is not computable.
        print(
            f"  WARNING: anchor {report.indexed_commit[:12]} is unknown to this "
            "repo — history was rewritten (rebase/squash) or never fetched; "
            "cannot compute drift. Re-anchor with `dummyindex context "
            "reconcile-stamp --to <commit>` at the last genuinely-reconciled "
            "commit, or `reconcile-stamp` after reconciling against HEAD."
        )
        return

    if report.anchor_status == AnchorStatus.CONTENT:
        print(
            f"  NOTE: anchor {report.indexed_commit[:12]} is not in this clone "
            "(rewritten history or shallow clone); drift comes from each feature's "
            "committed basis."
        )
    if report.unreadable_feature_records:
        print(
            "  WARNING: unreadable feature records: "
            f"{', '.join(report.unreadable_feature_records)}"
        )

    if report.anchor_status == AnchorStatus.NOT_ANCESTOR:
        print(
            "  CAUTION: anchor is not an ancestor of HEAD — the delta may "
            "include other branches' work."
        )

    if not report.has_drift:
        print("  in sync — nothing to reconcile.")
        return
    _print_blockers(report, stream=sys.stdout)
    if report.drifted_features:
        print(f"  drifted features:     {', '.join(report.drifted_features)}")
    if report.removed_files:
        print(f"  removed files:        {', '.join(report.removed_files)}")
    print(
        "  For each drifted feature: update its docs (`/dummyindex --recouncil "
        "<feature-id>` on Claude, `$dummyindex --recouncil <feature-id>` on Codex), "
        "then `dummyindex context reconcile-stamp --feature <feature-id>`. Then "
        "`dummyindex context reconcile-stamp` advances the anchor."
    )
    print(f"  council depth: {mode.value}")


def _print_blockers(report: ReconcileReport, *, stream: TextIO) -> None:
    """Print the two stamp-blocking categories (unassigned + awaiting)."""
    if report.unassigned_new_files:
        print(
            f"  unassigned new files: {', '.join(report.unassigned_new_files)}",
            file=stream,
        )
    if report.awaiting_enrichment:
        print(
            f"  awaiting enrichment:  {', '.join(report.awaiting_enrichment)}",
            file=stream,
        )
