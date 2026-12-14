# Plan — Close the open upgrade-path audit findings: cache collision, legacy ownership, junctions, update flow, bloat

> `spec.md` holds the findings and the decisions. Paths are relative to `dummyindex/context/` unless they start with `dummyindex/`, `tests/`, or `docs/`. Tasks group by file, so tasks in one wave share no file. Each task adds its own tests. `checklist.md` names them.

## Tasks

1. **T1, F2.** Add `entry_path` in `pipeline/io/cache.py` and use it in `load_cached` and `save_cached`. Point `_write_raw_entry` in `tests/context/pipeline/io/test_cache.py` and `_saved_entry` in `tests/context/pipeline/test_cache_prune.py` at it. Without that change, some tests fail and others pass for no reason.
2. **T2, F11, F18.** In `installer/ownership.py`, use `shared/atomic_io.is_link` in place of `_is_link`. Accept LF forms in `_matches`. Extract the empty-parent helper from `remove_family` and use it in `sync_family`. Add the no-stamp branch in `_baselines` and the hashes in `installer/legacy_fingerprints.py`.
3. **T3, F8, F10, F15.** Add `installed_version()` to `versioning.py`. Use it in `installer/common.py`, `cli/check.py`, `cli/status.py`, `cli/rebuild.py`, and `domains/config.py`. Fix the shadow warning. Keep unknown keys in `write_config`. Extend `test_versions_warns_on_shadowed_binary`.
4. **T4, B2, F16.** Add one tree serializer to `build/tree.py`. Use it in `build/navigation_refresh.py` and `domains/enrich.py`, and use `write_text_atomic` in `enrich.py`. Set `indent=0` in `build/coverage.py`.
5. **T5, F16.** Add the unique temporary helper to `shared/atomic_io.py`. Change `domains/buildloop/checklist.py`, `domains/doc_reorg/safety.py`, `domains/equip/lifecycle/manifest.py`, and `domains/reality_check/confidence.py`. `safety.py` copies bytes, so do not use `write_text_atomic` there.
6. **T6, B5.** Add the age filter in `domains/memory/emit.py`. Reuse `split_sections` and `section_date` from `domains/memory/parse.py`. Add the limits in the `_render_*` functions of `drift.py`, with a `+N more` line. Pass `today` in the two tests of `test_memory.py` that use dates from 2026-06-05.
7. **T7, B4.** Add the reminder test to `tests/context/cli/test_cli_doc_sync_policy_canary.py`.
8. **T8, B6, B8.** Shorten the template in `output/instructions.py`. Gate the two playbooks in `write_template_docs`. Give `_how_to_navigate_md` a `has_flows` argument with default `True` in `domains/features/render.py`, and pass the real value from the two writers. Update these tests: `test_ingest_writes_all_v0_files`, `test_build_all_writes_instruction_files`, `test_full_build_records_ownership_for_every_playbook`.
9. **T9, B8, F16.** Change `generate_index_md` and the fixed temporary file in `output/docs.py`. Omit stub text in `domains/features/helpers.py`. Update `test_index_md_handles_unknown_file`.
10. **T10, F14, F6.** Change `build/runner.py`, `build/incremental.py`, `cli/rebuild.py`, `cli/init.py`, and `installer/install/project_init.py` as the F6 and F14 decisions say. Add `discard_tree` to `build_all`, and pass it through `rebuild_changed`. Check the stamp restore at `incremental.py:164-173`. On a failed write, keep the old change baseline.
11. **T11, F5.** Use `is_link` in `installer/install/family_write.py`, `installer/install/orchestrate.py`, `installer/install/link_dispatch.py`, `installer/link/classify.py`, `installer/link/create.py`, `installer/common.py`, `installer/uninstall.py`, `installer/repair.py`, and `cli/check.py`. Add the junction branch to `classify.py`. Keep the user-scope allowlist.
12. **T12, F3.** Add `--adopt` in `installer/args.py`, a new `installer/adopt.py`, and `installer/install/orchestrate.py`. Reuse `family_is_pristine`, `is_link`, and `compare_versions`. Document the flag in `dummyindex/__main__.py`, `docs/COMMANDS.md`, and `docs/guide/07-cli.md`.
13. **T13, F16 lock.** Make `_acquire_lock` and `_lock_heartbeat` public in `build/context_upgrade.py`. Add the `PermissionError` case. Take the lock in `cli/rebuild.py`.
14. **T14, F19.** Change `installer/install/orchestrate.py`, `installer/uninstall.py`, `installer/common.py`, and `output/agents_md.py`. Add the global writer in `output/`. Keep `test_install_user_scope_skips_when_sentinel_present` green.
15. **T15, F9.** Rewrite steps 1 to 4 in `dummyindex/skills/update/SKILL.md`. Keep the heading `### 4. Verify the result`. Keep `test_update_skill_doc.py`, `test_update_path_skill_text.py`, and `test_skills_doc_hygiene.py` green.
16. **T16, close.** Add `CHANGELOG.md` entries, and name `--adopt` in one of them. Run the tests of this proposal, `ruff`, and the style check.

## Order

| Wave | Tasks | Reason |
|---|---|---|
| 1 | T1 to T9 | They share no file. |
| 2 | T10, T11 | T10 needs `cli/rebuild.py` after T3. T11 needs `ownership.py` after T2 and `common.py` after T3. |
| 3 | T12, T13 | T12 shares `orchestrate.py` with T11. T13 shares `cli/rebuild.py` with T10. |
| 4 | T14, T15 | T14 shares `orchestrate.py` with T12. T15 names the flag from T12. |
| 5 | T16 | It needs all code. |

## Risks

- `--adopt` moves unknown user files inside a skill family. The backup keeps them, and the output prints the backup path.
- CI runs on Ubuntu only. The junction tests with a real junction run on Windows only, so T11 also has tests with a fake `is_link`.
- T8 changes template text that many tests assert. Do not delete a fact to make a test pass.
- The planner saw three tests fail in a long Windows run and pass alone. They cover `gc delete --kind council` and the check runner.
