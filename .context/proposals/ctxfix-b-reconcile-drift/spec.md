# Spec — Lane B: per-feature committed doc basis, proof-based reconcile stamp, content-based drift

## Intent

The reconcile loop must run with no human. Today it hides drift:

- One bare `reconcile-stamp` marks every feature fresh. It does not check that any doc changed (`build/reconcile.py:258-297`).
- The drift baselines (`cache/doc-basis.json`, `cache/drift-acks.json`) are gitignored. Other clones and worktrees do not see them.
- A squash, rebase or shallow clone orphans the anchor. Then every feature reads as drifted (`build/reconcile.py:124-158`).
- A doc edit cannot clear a basis drift row, but the report says that it can (`drift.py:169-187`, `:314-317`).
- The mtime fallback lets one doc touch clear all rows of a feature (`drift.py:192-198`, `:401-414`).
- The stamp writes the anchor first and ignores later write failures (`build/reconcile.py:286-313`).
- Unowned detection sees only added paths. A corrupt `feature.json` is skipped with no warning (`build/reconcile.py:193-203`, `:412-418`).

This repo has 424 drifted files in 34 features (33 by the commit report). That drift must stay visible until an agent updates each feature. Nothing in this lane stamps it away.

Users: the agents that run build close-out, the `maintain` loop and the Stop gate.

## Decisions

1. **Per-feature committed basis.** Each feature gets `.context/features/<dir>/basis.json`. It records the content hash of each owned file and each feature doc at the last verification. It is committed (not under `cache/`), so every clone sees it. It moves with its feature folder.
2. **Content hash.** `basis_sha(data)` is the git blob sha of the bytes with CRLF changed to LF. A Windows checkout (`core.autocrlf=true`) and a Linux checkout give the same hash.
3. **Drift is content-based for a feature with a basis.** A feature with a basis is drifted when its current owned-file snapshot differs from `basis.files`. Files with a valid ack at the current hash do not count. Git history is not needed, so squash, rebase, shallow clone and off-git all work.
4. **A feature without a basis keeps today's signals.** These are the git delta since the anchor, then the legacy local `cache/doc-basis.json`, the manifest and mtime. No read path and no upgrade path seeds a basis from the working tree.
5. **Verification is explicit per feature.** `reconcile-stamp --feature <id>` writes that feature's basis. If the feature already has a basis, the command can refuse. It refuses when some file drifted and the feature docs did not change since that basis. When the docs changed, the command always rewrites the basis, also for a clean feature. So an old doc edit cannot count as proof for a later source change.

   A mechanical doc rewrite (restyle) can satisfy this check, so the agent must still name the feature.
6. **The no-doc-change exit.** A feature with no basis gets its first basis from `reconcile-stamp --feature <id>`. The command needs a doc proof when an owned file differs from the anchor and has no ack.

   Let S be the last commit since the anchor that changed such a file. At least one of `spec.md`, `plan.md` or `concerns.md` must differ from its content at the base commit. A feature with none of these docs needs such a change in another feature doc. A doc that does not exist at the base counts as changed.

   The base is the first parent of S, so a doc that changes in S counts. The base is HEAD while a source change is uncommitted. It is S when git finds no parent of S. When git cannot find the anchor or S, the command records the basis and prints a warning.

   For a feature with a basis, the verify can refuse with `docs_unchanged`. When the source change then needs no doc update (for example a formatter run), the agent runs `drift-ack --feature <id> --path <file> --reason "<why>"`. An ack at the current hash counts as verified for that file. It also clears the git-delta drift of that file for a feature with no basis.
7. **A bare stamp advances the anchor only when nothing is drifted.** It refuses while any feature is drifted, any file is unassigned, any feature awaits enrichment, or any `feature.json` is unreadable. `--force` and `--to` skip only the drift block, as today they skip the other blocks.

   The stamp never writes a basis. Only the per-feature verify does. This repo has 3 features (`freshness-statusline`, `lesson`, `observe`) with drift rows but no commit drift. A stamp-time basis would hide them.
8. **Write order.** The stamp writes `cache/manifest.json`, then `meta.json` last. A failed write returns `write_error`. The CLI exits 1 and the anchor does not move. All stamp, verify and ack writes run inside W0's `context_write_lock(context_dir)`.
9. **Orphaned anchor.** When the anchor commit is not in the repo and every feature has a basis, the status is `content`. It is not broken. The bare stamp re-anchors at HEAD when clean, with no flag. When some feature has no basis, the status stays `missing_from_repo`, and only those features plus content-drifted features are drifted.
10. **Acks are committed** at `.context/drift-acks.json`. The old `cache/drift-acks.json` is read only when the new file is absent. The first write moves its entries into the new file. A verify drops the acks of that feature, because the new basis includes them.
11. **No new command.** The automated path is the existing `maintain` loop plus the per-feature stamp. `maintain stamp --feature <id>` runs `reconcile-stamp --feature <id>`. Hooks stay read-only (the `hooks.py` invariant). The Stop gate text and the drift report text point at the per-feature stamp.

## Contracts

### `dummyindex/context/build/doc_basis.py` (new)

- `BASIS_FILE = "basis.json"`, `BASIS_VERSION = 2`.
- `FEATURE_DOC_NAMES` (moved from `drift._FEATURE_DOC_NAMES`), `CORE_DOC_NAMES = ("spec.md", "plan.md", "concerns.md")`.
- `blob_sha(data) -> str` (moved from `reconcile.py`). `reconcile.py` keeps the name importable.
- `basis_sha(data) -> str` = `blob_sha(data.replace(b"\r\n", b"\n"))`.
- `FeatureBasis(feature_id, files, docs, verified_commit=None)`, frozen dataclass.
- `read_basis(feature_dir) -> FeatureBasis | None`: `None` for a missing file, bad JSON, wrong shape or `basis_version != 2`. Never raises.
- `write_basis(feature_dir, basis) -> None`: `write_text_atomic`, `json.dumps(..., indent=2, sort_keys=True) + "\n"`. Raises `OSError`.
- `snapshot_files(root, rels) -> dict[str, str]`: `basis_sha` of each rel that is a readable file under `root`. Other rels are left out.
- `snapshot_docs(feature_dir) -> dict[str, str]`: `basis_sha` of each `FEATURE_DOC_NAMES` file that exists and of each `flows/*.md` file (key `flows/<name>.md`).
- `drifted_paths(basis, current, acked=None) -> tuple[str, ...]`: sorted paths that are only in `basis.files`, only in `current`, or have a different hash. A path in `current` where `acked(rel)` is true is left out.

`basis.json` shape:

```json
{"basis_version": 2, "docs": {"spec.md": "<sha>"}, "feature_id": "auth", "files": {"auth.py": "<sha>"}, "verified_commit": "<sha or null>"}
```

### `dummyindex/context/build/reconcile.py`

- `AnchorStatus.CONTENT = "content"`. `anchor_broken` stays true only for `MISSING_FROM_REPO`.
- `ReconcileReport.unreadable_feature_records: tuple[str, ...] = ()`: paths relative to `.context/`, for example `features/auth/feature.json`. `has_drift` includes it.
- `drifted_features` = content drift (features with a basis) ∪ git-delta drift (features without a basis).
- `removed_files` = owned paths (from `feature.json`) in scope that are not on disk, in the anchored and orphaned branches. The no-anchor and off-git branches stay empty, as today.
- `unassigned_new_files` (anchored branch) = (git-added paths ∪ existing paths in `map/files.json`) − owned − hidden. The orphaned branch keeps its `detect()` code-file scan. The no-anchor and off-git branches stay empty.
- `verify_feature(context_dir, root, feature_id) -> VerifyResult` with `VerifyStatus`: `verified`, `already_clean`, `unknown_feature`, `awaiting_enrichment`, `docs_unchanged`, `write_failed`.
- `StampResult` adds `write_error: str | None = None`.
- `_file_owners(context_dir)` keeps its signature (`build/coverage.py` imports it).

### `dummyindex/context/drift.py`

- Rows for a feature with a v2 basis compare `basis_sha`. A file with no entry in that basis is a row.
- A feature without a v2 basis uses the legacy chain. The mtime step compares against the **oldest** existing core doc (`spec.md`, `plan.md`, `concerns.md`). It uses the oldest legacy doc only when no core doc exists.
- `DriftReport.unreadable_feature_records`, included in `has_drift` and in the badge `anchored` count, rendered as its own section.
- The footer says: update the docs, then `reconcile-stamp --feature <id>`. Use `drift-ack` only when that refuses with unchanged docs and no doc update is needed.

### CLI

- `reconcile-stamp --feature ID`: per-feature verify. It cannot be used with `--force`, `--to` or `--heal-orphaned` (exit 2). Exit 0 for `verified` and `already_clean`. Exit 2 for `unknown_feature`. Exit 1 for the other statuses.
- A bare `reconcile-stamp` refusal lists drifted features with the remedy. `write_error` gives exit 1. A lock `TimeoutError` gives exit 1.
- `reconcile --json` adds `unreadable_feature_records`. The text output explains the `content` status.
- `drift-ack` records `basis_sha` on git (the content sha256 off git, as today), writes `.context/drift-acks.json`, and holds the lock.
- `maintain stamp --feature ID` runs the per-feature verify. `--force`, `--to` and `--heal-orphaned` on `maintain stamp` give a usage error (exit 2).

## Non-goals

- No hook writes `.context/`. `hooks.py` does not change.
- No change to `.context/.gitignore`. The new committed files are outside `cache/`.
- `cache/manifest.json` stays where it is. Lane C owns its future.
- No new subcommand. No change to `enums.py` or `cli/__init__.py`.
- No run of `reconcile`, `reconcile-stamp` or any `.context/` write on this repo. The manager schedules those.

## Acceptance

- [ ] A bare `stamp_reconciled` refuses while a feature is drifted, and `meta.json` bytes do not change (`tests/context/build/test_reconcile_per_feature_basis.py`).
- [ ] `verify_feature(..., "auth")` writes `features/auth/basis.json` with `basis_version` 2, and feature `db` stays in `drifted_features` (same file).
- [ ] With no basis, `verify_feature` refuses until a core doc changes in or after the last source change (`tests/context/build/test_first_verify_source_commit.py`). An ack for each changed file also lets it pass (`tests/context/cli/test_first_verify_ack_exit.py`).
- [ ] A second verify with unchanged docs returns `docs_unchanged`. After `drift-ack` at the current hash, the feature leaves `drifted_features` (same file).
- [ ] Commit a file with LF and rewrite it with CRLF in the worktree. A feature with a basis then gets no drift (`tests/context/build/test_doc_basis.py`).
- [ ] Take an orphaned anchor and a basis for every feature. The status is `content`, and only the feature with changed content is drifted. A clean bare stamp re-anchors at HEAD (`tests/context/build/test_reconcile_orphan_content.py`).
- [ ] When `write_manifest` raises `OSError`, the stamp returns `write_error` and `meta.json` keeps the old anchor (`tests/context/build/test_reconcile_per_feature_basis.py`).
- [ ] A committed modification of an unowned file listed in `map/files.json` appears in `unassigned_new_files`. A corrupt `feature.json` appears in `unreadable_feature_records` and blocks the stamp (`tests/context/build/test_reconcile_orphan_content.py`).
- [ ] For a feature with no basis, one fresh core doc out of three does not clear an mtime row. All three fresh clears it (`tests/context/test_drift_basis_v2.py`).
- [ ] The gate block reason contains `reconcile-stamp --feature` and `drift-ack`, and does not contain `just run` (`tests/context/test_reconcile_gate_wording.py`).
- [ ] Acks go to `.context/drift-acks.json`. The legacy `cache/drift-acks.json` is read only when the new file is absent (`tests/context/domains/test_drift_acks_committed.py`).
- [ ] The full lane test command in `plan.md` (task 9) passes, except failures listed in `D:/temp/ctxfix/baseline-failures.txt`.

<!-- dummyindex:consistency:begin -->
## Consistency

**Related features:**

- `feature-taxonomy`
- `feature-taxonomy`
- `session-memory`

**Conventions to honor:**

- `conventions/coding-practices.md`
- `conventions/data-access.md`
- `conventions/folder-organization.md`
- `conventions/naming.md`
- `conventions/testing.md`

<!-- dummyindex:consistency:end -->
