# Documentation reorganizer — spec

confidence: INFERRED

## Intent

Reorganise the prose docs of a repo in place, and keep every edit reversible. The domain `context/domains/doc_reorg/` and the CLI `cli/doc_reorg.py` discover the rewritable in-repo docs. They refuse to work unless git is a complete undo. They snapshot the docs before an edit and restore them on request.

This code never rewrites a doc. The running session does that with the Edit tool, and the user confirms each file (`cli/doc_reorg.py:1-7`, `dummyindex/context/domains/doc_reorg/__init__.py:1-6`). This package is the safety net only: refuse on a dirty tree, back up, and restore honestly (`dummyindex/context/domains/doc_reorg/safety.py:1-8`).

## User-visible behavior

`dummyindex context doc-reorg <action>` has four actions (`dummyindex/context/domains/doc_reorg/enums.py:8-14`). A missing or unknown action prints the action list to stderr and exits 2 (`cli/doc_reorg.py:29-36`). An unknown flag exits 2 (`cli/doc_reorg.py:43-47`).

- **guard** exits 0 and prints "working tree clean — safe to reorg" for a clean tree. It exits 1 with the reason on stderr for a dirty tree or an unknown git state (`cli/doc_reorg.py:50-60`).
- **list** prints the repo-relative docs in scope, one per line, then a count. With `--json` it prints a JSON array (`cli/doc_reorg.py:62-70`). Only `.md`, `.mdx`, `.rst`, and `.txt` files are in scope (`discovery.py:19`).
- **backup** checks the clean tree itself with `require_clean_tree`. It exits 1 on a dirty or unknown tree before it copies a file (`cli/doc_reorg.py:76-82`). It copies each doc under `.context/_doc_backups/<utc>/` and writes `manifest.json`. It prints the count and the exact restore command (`cli/doc_reorg.py:89-97`). A `BackupError` exits 1.
- **restore** needs `--from <backup-dir>`. A missing flag exits 2 (`cli/doc_reorg.py:101-104`). It prints the restored count. It warns about manifest entries with no backup copy (`skipped`). It lists docs that the reorg created and restore left in place (`created_since`). It points to `git clean -fd` for a full rollback (`cli/doc_reorg.py:110-127`). A `BackupError` exits 2.

**Gating.** `require_clean_tree` raises `DirtyTreeError` unless the tree is clean. It refuses an unknown git state, because that state cannot promise reversibility. `allow_dirty=True` overrides it (`dummyindex/context/domains/doc_reorg/safety.py:49-67`). A clean tree makes `git restore` and `git clean` a complete undo.

The reorg phase is always in the pipeline as Phase 5.5 (`dummyindex/skills/council/60-doc-reorg.md:1-5`). `/dummyindex --reorg-docs` runs only that phase. For that reason `backup` enforces the gate and does not trust the operator to run `guard` first. A snapshot of a dirty tree would record modified docs as originals. A later `restore` would then rebuild the dirty state.

`restore` is not gated on purpose. Restore is the recovery path.

**Backup.** It keeps the repo-relative layout and skips any doc that resolves outside the repo (`dummyindex/context/domains/doc_reorg/safety.py:89-100`). It appends `_doc_backups/` to `.context/.gitignore` before the first copy (`dummyindex/context/domains/doc_reorg/safety.py:84-85,176-186`). A failed copy then leaves no untracked backup file.

## Contracts

The package re-exports the public surface (`dummyindex/context/domains/doc_reorg/__init__.py:10-28`):

- `discover_doc_files(root: Path) -> tuple[Path, ...]` returns the absolute paths of every rewritable doc, deduplicated and sorted. It drops a doc whose resolved path is outside the repo (`discovery.py:26-38`).
- `git_is_clean(root: Path) -> bool | None` returns `True` for clean, `False` for dirty, and `None` when git is missing or fails (`dummyindex/context/domains/doc_reorg/safety.py:28-46`).
- `require_clean_tree(root, *, allow_dirty=False) -> None` raises `DirtyTreeError` on a dirty or unknown tree (`dummyindex/context/domains/doc_reorg/safety.py:49-67`).
- `backup_docs(root, files, *, timestamp=None) -> DocBackup` updates the gitignore, copies the docs, and writes the manifest. It raises `BackupError` on `OSError` (`dummyindex/context/domains/doc_reorg/safety.py:70-114`).
- `restore_backup(root, backup_dir) -> RestoreResult` copies each doc back through a `.tmp` file and `replace`. It raises `BackupError` for a missing or invalid manifest and for an entry that escapes its directory (`dummyindex/context/domains/doc_reorg/safety.py:117-173`).
- `DocReorgAction(str, Enum)` has `GUARD`, `LIST`, `BACKUP`, and `RESTORE` (`dummyindex/context/domains/doc_reorg/enums.py:8-14`).
- `DocBackup` (frozen) holds `backup_dir`, `files`, and `created_at` (`models.py:9-22`).
- `RestoreResult` (frozen) holds `backup_dir`, `restored`, `created_since`, and `skipped` (`models.py:25-46`).
- `DocReorgError` is the base. `DirtyTreeError` and `BackupError` extend it (`errors.py:6-17`).

## Examples

```
# 1. Pre-check, then snapshot before the session rewrites docs.
$ dummyindex context doc-reorg guard
doc-reorg guard: working tree clean — safe to reorg.        # exit 0
$ dummyindex context doc-reorg backup
doc-reorg backup: 7 doc(s) -> /repo/.context/_doc_backups/20260617T0900Z

# 2. A dirty tree refuses (cli/doc_reorg.py:56-58).
$ dummyindex context doc-reorg guard
doc-reorg guard: working tree has uncommitted changes; ...  # exit 1 (stderr)

# 3. Restore after a reorg that also created a file.
$ dummyindex context doc-reorg restore --from /repo/.context/_doc_backups/20260617T0900Z
doc-reorg restore: restored 7 doc(s).
  1 file(s) the reorg created are left in place — drop them with `git clean -fd` ...
```

`tests/context/domains/test_doc_reorg.py:84-219` pins the round trip, created-file reporting, manifest path traversal, partial backups, and the CLI exit codes.
