# Documentation reorganizer — plan

confidence: INFERRED

## Bounded context

This feature owns one thing: **the safety net around an in-place doc reorg, never the reorg itself.** The running session rewrites the docs with the Edit tool, and the user confirms each file. This code discovers the docs in scope. It gates on a reversible git state and snapshots before any edit. It restores honestly (`dummyindex/context/domains/doc_reorg/__init__.py:1-6`, `dummyindex/context/domains/doc_reorg/safety.py:1-8`). The package defends one invariant: *from a clean starting tree, `git restore` plus `git clean` is always a complete undo.*

## Where it lives

The domain `dummyindex/context/domains/doc_reorg/` holds these files:

- `enums.py` holds the four actions.
- `discovery.py` holds the scope rules.
- `safety.py` holds the guard, backup, and restore code.
- `models.py` holds `DocBackup` and `RestoreResult`.
- `errors.py` holds the typed errors.
- `__init__.py` re-exports the public surface.

The CLI seam is `dummyindex/context/cli/doc_reorg.py`, dispatched as `context doc-reorg`. The tests are in `tests/context/domains/test_doc_reorg.py`.

The feature also lists `dummyindex/context/domains/equip/wiring/safety.py`. That file is equip's never-clobber guard for `.claude/`. It shares only a file name with `doc_reorg/safety.py` and has no code link to this feature.

## Architecture

The CLI parses the action and the scope, calls one domain function, and maps errors to exit codes (`cli/doc_reorg.py:18-128`). The domain discovers docs, gates on a clean tree, snapshots with a manifest, and restores from it. Its only writes go to the backup tree and back from it. An arbitrary in-place edit stays the session's job.

## Dependencies

**Upstream:**

- `source_docs.discovery.discover_default_doc_paths` seeds the scope. Discovery then expands doc directories and keeps rewritable text (`discovery.py:13-15,30-38`). A change to default-doc discovery widens or narrows the reorg scope with no warning.
- The shared CLI helpers `parse_path_and_root`, `parse_kv_flags`, and `resolve_context_root` handle scope, root, and `--from` (`cli/doc_reorg.py:15,41-48`). Their flag rules live upstream.

**Internal cycle, on purpose.** `restore_backup` calls `discover_doc_files` again to compute `created_since` (`dummyindex/context/domains/doc_reorg/safety.py:164-166`). So `safety` depends on `discovery` on the restore path. The same function defines the backup scope and the docs that appeared since. The price is a second discovery run.

**Downstream:** the CLI is the only caller. Nothing imports `doc_reorg` internals.

## Data model

**`DocBackup`** (frozen, `models.py:9-22`) is the snapshot manifest:

- `backup_dir` is the absolute path of `.context/_doc_backups/<utc>/`.
- `files` holds the sorted, repo-relative POSIX paths that were captured.
- `created_at` is the UTC stamp that names the folder.

`backup_docs` writes it as `manifest.json` (`dummyindex/context/domains/doc_reorg/safety.py:103-110`).

**`RestoreResult`** (frozen, `models.py:25-46`) is the outcome of a restore (`dummyindex/context/domains/doc_reorg/safety.py:168-173`):

- `restored` lists docs that were overwritten or recreated.
- `created_since` lists docs that exist now and are not in the backup. The reorg created them. Restore leaves them in place.
- `skipped` lists manifest entries whose backup copy is missing. A short restore then never reads as complete.

**Layout on disk.** `<root>/.context/_doc_backups/<utc>/<repo-relative-path>` mirrors the source tree. The manifest sits at the snapshot root. `.context/.gitignore` carries `_doc_backups/`.

## The safety-gate pattern

One pattern recurs: **refuse before you write**. Each gate aborts before the file it guards changes. The path-escape gate runs per entry, so an escape in a later entry stops the restore after the earlier entries were restored.

1. **Reversibility gate.** `require_clean_tree` refuses to continue unless git can serve as the undo (`dummyindex/context/domains/doc_reorg/safety.py:49-67`). Both `guard` and `backup` call it (`cli/doc_reorg.py:55,77`).
2. **Path-escape gate.** `restore_backup` raises `BackupError` when a manifest entry resolves outside `backup_dir` or `root`. The check runs before the write of that entry (`dummyindex/context/domains/doc_reorg/safety.py:138-150`).
3. **Cleanup gate.** Each restore write goes to a `.tmp` file and then `replace`. A failed write removes its `.tmp` file (`dummyindex/context/domains/doc_reorg/safety.py:154-161`).

## Key decisions

- **Refuse on a dirty or unknown git state.** Without git there is no authoritative undo, so a promise of reversibility would be false (`dummyindex/context/domains/doc_reorg/safety.py:57-67`). `allow_dirty=True` is the one escape hatch, and it exists in the library only.
- **Gitignore the backup.** `_ensure_backup_ignored` adds `_doc_backups/` so the snapshot does not dirty the tree that the guard certified clean (`dummyindex/context/domains/doc_reorg/safety.py:176-186`). It runs before the copy loop, so a failed copy leaves no untracked file (`dummyindex/context/domains/doc_reorg/safety.py:84-85`).
- **Rewritable text only.** Discovery keeps four extensions and skips `.git`, `node_modules`, `.venv`, `venv`, `__pycache__`, `.context`, and dot directories (`discovery.py:19-23,52-54`). Discovery also drops a doc whose resolved path is outside the repo (`discovery.py:36-38`). An in-place text edit must never corrupt a binary.
- **Restore reports and never deletes.** Restore recreates backed-up docs and lists `created_since`. It leaves `git clean -fd` to the user. A delete of a file that has no backup is the one irreversible act in the flow (`cli/doc_reorg.py:121-127`).
- **Surface partial backups.** `skipped` makes a restore from a short or tampered backup report that fact (`dummyindex/context/domains/doc_reorg/safety.py:151-153`).
- **Exit codes follow the cause.** Code 2 means a usage error: a bad or missing action, a missing `--from`, an unknown flag, or a restore `BackupError`. Code 1 means a refused guard, a refused backup, or a backup `BackupError` (`cli/doc_reorg.py:33-109`).
- **Guard and backup share one gate.** Both call `require_clean_tree`, so the dirty-tree rule has one source (`cli/doc_reorg.py:50-60,72-82`).

## Open questions

- `require_clean_tree` tells the user to pass `--allow-dirty` (`dummyindex/context/domains/doc_reorg/safety.py:61,66`). The CLI has no such flag, so the flag exits 2 as unknown (`cli/doc_reorg.py:43-47`). Add the flag, or change the message.
- `git_is_clean` runs `git status --porcelain` on each call and does not set `GIT_OPTIONAL_LOCKS=0` (`dummyindex/context/domains/doc_reorg/safety.py:34-46`). The cost is small today. A flow that chains many actions pays it each time.
