## Data integrity

- **Backup writes are not atomic.** The one mandatory persistence rule is tmp file plus `replace` (`.context/conventions/data-access.md:5-7`). `backup_docs` copies each doc with `shutil.copy2` (`dummyindex/context/domains/doc_reorg/safety.py:99`). It writes the manifest with a plain `write_text` (`dummyindex/context/domains/doc_reorg/safety.py:108-110`). The gitignore update is a plain read-modify-write (`dummyindex/context/domains/doc_reorg/safety.py:184-186`). A crash mid-copy leaves a truncated file, and restore later copies it back as the original (`dummyindex/context/domains/doc_reorg/safety.py:154-158`). A half-written manifest fails to parse, which `restore_backup` reports as a `BackupError` (`dummyindex/context/domains/doc_reorg/safety.py:130-133`). Restore itself writes atomically, so the chain is only as strong as the backup half. Fix: use `write_text_atomic` for the manifest and gitignore, and copy through a `.tmp` file.

- **A short backup passes at backup time.** `backup_docs` skips a path that is not a file (`dummyindex/context/domains/doc_reorg/safety.py:91-92`). It also skips a path that resolves outside the repo (`dummyindex/context/domains/doc_reorg/safety.py:93-96`). The manifest holds only what was captured. No check compares the captured count with the input count. The CLI reports `len(backup.files)` as success (`cli/doc_reorg.py:93`). `skipped` appears only at restore time (`dummyindex/context/domains/doc_reorg/safety.py:151-153`). That is after the destructive session has run. Fix: warn at backup time when the counts differ.

- **An out-of-repo doc drops with no message.** `discover_doc_files` resolves each path and keeps only the paths inside `root` (`dummyindex/context/domains/doc_reorg/discovery.py:36-38`). `backup_docs` also skips such a path (`dummyindex/context/domains/doc_reorg/safety.py:93-96`). Neither step reports the drop, so the count from `list` hides it. This comes from reading the code and from a test that fakes the path. Fix: print each skipped path.

- **Restore is per file and not all-or-nothing.** The first `OSError` removes its `.tmp` file and raises `BackupError` (`dummyindex/context/domains/doc_reorg/safety.py:159-161`). Files that were restored before the failure stay restored, and later files stay unrestored. The error does not say how far the restore got. The starting tree was clean, so `git restore` still undoes the work. Fix: collect per-file errors into `skipped` and continue.

- **`created_since` trusts live discovery.** `restore_backup` computes `current - backed_up` from a fresh `discover_doc_files` run (`dummyindex/context/domains/doc_reorg/safety.py:164-166`). The manifest holds no record of the backup scope. If the scope widened since the backup, a pre-existing doc appears as "created by the reorg". The CLI then tells the user to run `git clean -fd` (`cli/doc_reorg.py:121-127`). That command can delete a file that the reorg never touched. Fix: store the scope in the manifest, and compute the difference against it.

- **LOW: the ignore update can still dirty a tracked file.** `_ensure_backup_ignored` now runs before the copy loop (`dummyindex/context/domains/doc_reorg/safety.py:84-85`). When `.context/.gitignore` is tracked and lacks the line, the append leaves a modified tracked file (`dummyindex/context/domains/doc_reorg/safety.py:176-186`). The tree is then no longer the clean tree that the guard certified. The generated `.context/.gitignore` already holds `_doc_backups/`, so this repo is safe. Fix: ask the user to commit the ignore line first.

## Security

- **LOW: a symlink inside the repo redirects a restore write.** The escape gate resolves `root / rel` and requires the result inside `root` (`dummyindex/context/domains/doc_reorg/safety.py:142-146`). The write then goes to that resolved path (`dummyindex/context/domains/doc_reorg/safety.py:154-158`). A symlinked directory planted inside the repo after the backup sends the restore of `sub/x.md` to `real/x.md`. A link that leaves the repo is refused. The gate proves the final path is inside the repo and does not prove that no link was crossed. The success line names the manifest path, not the written path (`cli/doc_reorg.py:113`). The attacker needs write access to the repo. Fix: refuse when any component of `root / rel` is a symlink.

- **The gate and the manifest are covered by tests.** The tests cover a path-traversal manifest (`tests/context/domains/test_doc_reorg.py:125-139`). They cover a dirty tree and a non-git tree for `backup` (`tests/context/domains/test_doc_reorg.py:197-214`). No concern.

## Product surface

- **No preview exists before the session edits.** `list` shows the docs in scope and a count (`cli/doc_reorg.py:62-70`). No command shows the planned changes. The user backs up first and then sees the edits one at a time.

- **The undo command is printed once.** The restore command appears on the backup line only (`cli/doc_reorg.py:95-97`). No command lists backups or names the newest one. A user who loses the terminal output must browse `.context/_doc_backups/` by hand.

- **`restore` recommends a blunt command.** The CLI says to run `git clean -fd` for the files in `created_since` (`cli/doc_reorg.py:121-127`). That command removes every untracked file in the repo, not only the listed files. The message does not suggest `git clean -nd` first. The list may also be wrong when the scope changed (see Data integrity).

- **A rename reads as a create.** If the session renames `a.md` to `b.md`, restore recreates `a.md` and lists `b.md` in `created_since` (`dummyindex/context/domains/doc_reorg/safety.py:164-166`). The user then drops `b.md` and loses the reorg output for that doc. The report gives no hint of that cost.

- **Confirmation fatigue has no bound.** The session asks for one confirm per file (`cli/doc_reorg.py:5-6`). `list` prints only a count (`cli/doc_reorg.py:69`). A repo with dozens of docs gives dozens of prompts, with no progress count. That invites rubber-stamping.
