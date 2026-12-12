# Spec — Close the open upgrade-path audit findings: cache collision, legacy ownership, junctions, update flow, bloat

## Intent

An audit of the upgrade path found defects in repos that older versions of `dummyindex` indexed. Later commits fixed some of them. This proposal fixes the rest. It helps each person who upgrades `dummyindex` on a current repo.

This spec is self-contained. The source audit workspace can go to the context GC after this proposal lands on a branch.

All paths are relative to `dummyindex/context/` unless they start with `dummyindex/`, `tests/`, `docs/`, or `.context/`. All line numbers are for commit `876a1a95`.

## Open findings

`Proof` shows how the planner confirmed the finding on 2026-12-12. `Run` means a script showed the defect. `Code` means the planner read the code only.

| ID | Severity | Defect | Location | Proof |
|---|---|---|---|---|
| F2 | high | The cache key is content only, but the payload holds a path. `b/mod.py` gets the nodes of the identical `a/mod.py`. | `pipeline/io/cache.py:376,410`, `pipeline/extract/__init__.py:166-168` | Run |
| F3 | high | The legacy catalogue knows only `0.36.0`. An older skill family stays unproven, and each install exits 1. No flag adopts it. | `installer/legacy_fingerprints.py:7`, `installer/ownership.py:115` | Code |
| F5 | medium | A Windows junction passes `is_symlink()` as false. The write then refuses, and the install is partial. A rename through a junction can empty its target. | `installer/install/family_write.py:66,128`, `installer/install/orchestrate.py:127,235`, `installer/link/classify.py:220`, `installer/common.py:280`, `cli/check.py:467,475` | Run |
| F6 (rest) | medium | A full build writes the new version stamp first. A graph or catalog failure gives only a warning. `init` and `install` then advance the stamp in any case. | `build/runner.py:232,264,387`, `installer/install/project_init.py:173-186`, `cli/init.py:237` | Code |
| F8 | medium, latent | An editable install reads the version from old package metadata. The two values agree today. | `installer/common.py:15-20` | Code |
| F9 | medium | The update skill reads one binary, reinstalls a second one, and can verify a third one. | `dummyindex/skills/update/SKILL.md` steps 1 to 4 | Code |
| F10 | medium | The shadow warning reports a binary that shadows itself (`dummyindex` against `dummyindex.exe`). Its labels are wrong for the other cases. | `cli/check.py:521` | Run |
| F11 | medium | `sync_family` leaves empty folders. The family is then unproven for all later runs. | `installer/ownership.py:140,213` | Run |
| F14 | low | A full build writes `tree.json` new and discards curated abstracts. The automatic paths give no warning. | `build/runner.py:395`, `build/incremental.py:157` | Code |
| F15 | low | A config migration drops unknown keys. A test key `owner_note` disappeared. | `domains/config.py:622,760` | Run |
| F16 (rest) | low | Six modules write through a fixed `<name>.tmp` file. A rebuild takes no lock. | `domains/buildloop/checklist.py:249`, `domains/doc_reorg/safety.py:155`, `domains/enrich.py:179,215`, `domains/equip/lifecycle/manifest.py:54`, `output/docs.py:373`, `domains/reality_check/confidence.py:157,194` | Code |
| F18 | low | A `tokens.md` file with CRLF, or an old stock copy, stays unproven. | `installer/ownership.py:105-120`, `installer/common.py:233` | Run |
| F19 | low | The `~/.claude/CLAUDE.md` block has no markers. No run refreshes it or removes it. The `AGENTS.md` list omits `dummyindex-fleet`. | `installer/install/orchestrate.py:421`, `output/agents_md.py:46-49` | Code |
| B2 | bloat | `tree.json` and `coverage.json` use `indent=2`. `tree.json` also stores empty fields. | `build/tree.py:331`, `build/navigation_refresh.py:158`, `domains/enrich.py:216`, `build/coverage.py:32,84` | Run |
| B4 (rest) | bloat | A person maintains the per-turn reminder by hand. The copies agree today, and no test compares them. | `output/bootstrap.py:90` | Code |
| B5 | bloat | SessionStart shows a memory entry from 2026-06-22. The drift report has no row limit. | `domains/memory/emit.py:33-61`, `drift.py:336,355,429` | Run |
| B6 | bloat | `HOW_TO_USE.md` has 14,394 bytes. `HOW_TO_NAVIGATE.md` describes flows, but all 36 flow counts are 0. | `output/instructions.py`, `domains/features/render.py:117` | Run |
| B8 (rest) | bloat | `INDEX.md` lists 508 files and describes 22. A merge copies stub text into `supporting.md`. Each repo gets the endpoint and migration playbooks. | `output/docs.py:88`, `domains/features/helpers.py:59`, `output/instructions.py:742` | Code |

## Findings that this proposal excludes

| ID | State | Evidence |
|---|---|---|
| F1, B1 | fixed in `876c43b3` | `_prune_shards` in `export/storage.py` |
| F4 | fixed in `876c43b3` | `RETIRED_CONTEXT_PATHS` in `build/upgrade.py` |
| F7 | fixed in `876c43b3` | `SCHEMA_VERSION = 2` in `build/meta.py:20` |
| F12 | fixed in `876c43b3` | `scope_cache_to_version` in `pipeline/io/cache.py:303` |
| F13 | fixed in `876c43b3` | `advance_version_stamp` in `build/enriched_refresh.py:372` |
| F17 | fixed in `a31b0148` | `prune_cache` in `pipeline/io/cache.py:215` |
| B3 | superseded by `876a1a95` | `gc delete --kind council` removes committed drafts, and git can restore them. An ignore rule would break `gc delete --auto` for new drafts. |
| B7 | done in `433909d6` | A GC sweep closed out 18 proposals. |
| B8, generic symbol names | fixed in `a31b0148` | `_is_generic_symbol` in `domains/features/docs.py` |

## Decisions

### Cache and ownership

- **F2.** The entry name is `sha256(file_hash + NUL + str(path))`. A public `entry_path(path, root)` returns the file. `load_cached`, `save_cached`, and the test helpers use it. `file_hash` keeps its meaning, because `files.json` and drift use it. No run opens an old entry, and `prune_cache` removes it later.
- **F11.** `sync_family` removes the folders that it empties. It shares one helper with `remove_family`. `family_is_pristine` accepts empty folders, so a stuck install recovers.
- **F18.** A hash match also accepts the LF form of a CRLF file. For `dummyindex-commands` without a manifest, `_baselines` returns the hash of each released `tokens.md`. No stamp is necessary.

### Adopt and links

- **F3.** Add `install --adopt`. The planner rejects a catalogue for each old tag, because each version rendered its files differently.
- **F3, order.** Adopt runs after all `sys.exit` gates and before the first family write.
- **F3, safety.** A family with a newer or unknown stamp stays, unless the person passes `--force-downgrade`. The flag moves with `os.rename` only. It never moves a link, and it refuses a linked backup folder. It never overwrites a backup.
- **F3, backup.** The folder is `<host-root>/dummyindex-backup/<family>/`. A second backup gets a `.1` suffix. The folder holds a `.gitignore` with `*`.
- **F3, commands.** Test `tokens.md` alone, not the commands folder. Move only package file names.
- **F3, default.** Without the flag the behaviour stays the same. The error message names the flag.
- **F5.** All link tests in `installer/` and `cli/check.py` use `shared/atomic_io.is_link`. The user-scope allowlist stays. A junction to the canonical family gets the same result as a symlink to it. A junction to another target stays, and the installer reports it.

### Build and version

- **F6.** `BuildResult` gets a `failed` field. When a graph or catalog write fails, `build_all` restores the stored version and `indexed_commit` before it returns. A new index gets `unknown` and null.
- **F6, baseline.** A failed build also keeps the old change baseline, as the refresh path does. That baseline is `map/files.json` and the cache manifest. The next `rebuild --changed` then does the work again.
- **F6, surfaces.** `build_all` then writes `PROJECT.md` again. `init` and `install` pass `failed` to the upgrade step, so the stamp stays. `rebuild` exits 1.
- **F8.** One function, `installed_version()`, lives in `versioning.py`. A source checkout reads `pyproject.toml`. All other installs read the package metadata. All five version readers use it.
- **F10.** Compare paths after you remove the `.exe`, `.cmd`, or `.bat` suffix. Use neutral labels. Add a second warning for a repo binary that hides a later binary on `PATH`.
- **F14.** `build_all` uses `refresh_tree` in place of `write_tree` when `tree.json` exists. It runs before the new `files.json`. An unreadable `tree.json` goes to `_doc_backups/` with a warning, and the build writes a new tree. `rebuild --full` discards the fields, with or without `--changed`.
- **F15.** `write_config` keeps unknown keys at the top level and in `build`.
- **F16.** Writers use `shared/atomic_io`. One helper there gives a unique temporary file for byte copies and for the two-file stage. Text files then keep LF on Windows.
- **F16, lock.** All three `rebuild` forms take the `upgrade.lock` file after the scan root check. A held lock exits 1 with a message. Hooks never run `rebuild`. The heartbeat keeps a long run from a reclaim. A `PermissionError` on Windows counts as held.
- **F16, lock scope.** `init` and `install` stay unlocked, because their upgrade step takes the lock itself.

### Update flow and text

- **F9.** The skill resolves `command -v dummyindex` one time. It reinstalls that environment and runs that path in later steps. It names `--adopt` as an option that needs the consent of the person.
- **F19.** The registration text carries its own begin and end markers. A global writer in `output/` uses `bootstrap_claude_md` with these markers, and it accepts a symlinked `~/.claude`. Replace an exact old block. Keep an edited old block. 
- **F19, removal.** `uninstall` removes only the marked block. Build the workflow list from `SIBLING_SKILLS`.
- **B2.** Omit `overview_ref` and `detail_ref` when null. Omit `labels` and `evidence` when empty. Keep `abstract` and `confidence`.
- **B2, layout.** All three tree writers share one serializer with `indent=0`. `coverage.json` also uses `indent=0`. The schema version does not change, because no reader requires the four keys.
- **B4.** Check the reminder against `_POLICY_INVARIANTS` in the current policy test. Do not change the text.
- **B5.** Hide `now.md` entries that are older than 30 days, and show their count. `render_session_start` takes a `today` argument. 
- **B5, drift.** Limit the drift report in the render functions only. It shows 10 features and 5 files for each feature. Each other list shows 20 files. `compute_drift` keeps all rows.
- **B6.** Keep `HOW_TO_USE.md` at 8,000 bytes or less. Each fact stays, or it moves to a named file that a test checks. Mention flows only when a feature has a flow.
- **B8.** `INDEX.md` lists described files, and it counts the other files for each folder. A merge omits an unedited stub.
- **B8, playbooks.** The migration playbook needs a `migrations` folder. The endpoint playbook needs an `api`, `routes`, `endpoints`, or `controllers` folder. Without `map/files.json`, write all playbooks. No run deletes a current playbook.

## Out of scope

- A hash catalogue for each release tag.
- A lock for `init` and `install`.
- Direct edits of `.context/` content. The closing reconcile updates `conventions/data-access.md`, which still describes the old cache key and temporary names.

## Acceptance

Each item is a `pytest` test on a temporary folder. `checklist.md` names the test for each finding.

- [ ] Two identical files in two folders give nodes with two different `source_file` values, on a cold and a warm cache.
- [ ] `install --adopt` on an edited family exits 0 and keeps the old bytes in the backup folder.
- [ ] A fake `is_link` shows that the installer handles a junction on each system.
- [ ] A failed graph write leaves the version stamp and `indexed_commit` unchanged after `build_all` and after `init`.
- [ ] After a failed full build, the next `rebuild --changed` does not quick-exit.
- [ ] A full build keeps a curated abstract, and `rebuild --changed --full` discards it.
- [ ] `write_config` keeps an unknown key.
- [ ] One binary with two spellings gives no shadow warning.
- [ ] A `tree.json` from the new serializer has no empty `labels` key and no null `overview_ref`.
- [ ] The test files of this proposal and `ruff check` pass. CI runs the full suite.

<!-- dummyindex:consistency:begin -->
## Consistency

**Related features:**

- `index-lifecycle`
- `audit-panel`
- `preflight`

**Conventions to honor:**

- `conventions/coding-practices.md`
- `conventions/data-access.md`
- `conventions/folder-organization.md`
- `conventions/naming.md`
- `conventions/testing.md`

<!-- dummyindex:consistency:end -->
