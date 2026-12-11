# Checklist — Lane C update path: non-destructive upgrade rewrites template-owned docs, stamp moves last, version-keyed migrations, visible failures

> Each item names its task in `plan.md` (T1–T11), its files, and its check. Write the new test first, see it fail, then fix the source. Tick `- [x]` only after the check passes. Tests use `tmp_path` only.

## Wave 1 — leaf modules

- [x] T1: `linguist_generated_paths()` + `_STAMP_FIX_COMMAND = "dummyindex context upgrade"` (`dummyindex/context/build/upgrade.py`, new `tests/context/build/test_update_path_gitattributes.py`, and an updated expected line in `tests/context/build/test_upgrade.py`). Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_gitattributes.py tests/context/build/test_upgrade.py -q`
- [x] T2: drop sections the generator no longer emits, and drop a dead `_Version` line. Extend overview names and add `refresh_version_line` (`dummyindex/context/build/navigation_refresh.py`, new `tests/context/build/test_update_path_summaries.py`). Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_summaries.py -q`
- [x] T3: upgrade hook prints `UPGRADE_FAILED_LINE` and the last 5 output lines instead of `2>/dev/null || true` (`dummyindex/context/hooks_requirements.py`, new `tests/context/test_update_path_hook.py`). Check: `.venv/Scripts/python -m pytest tests/context/test_update_path_hook.py tests/context/test_hooks_requirements.py -q`

## Wave 2 — template writer

- [x] T4: `write_template_docs` + `playbooks/ownership.json` hash ownership for every playbook + linguist list rendered from `linguist_generated_paths()` + HOW_TO_USE upgrade bullet. Remove `_CREATE_ONLY_PLAYBOOKS` (`dummyindex/context/output/instructions.py`, new `tests/context/output/test_update_path_templates.py`, and delete `test_gc_context_playbook_is_create_only` in `tests/context/output/test_instructions.py`). Check: `.venv/Scripts/python -m pytest tests/context/output/test_update_path_templates.py tests/context/output/test_instructions.py tests/context/output/test_template_style.py -q`

## Wave 3 — both build paths call the writer

- [x] T5: refresh calls `write_template_docs` before the stamp. It skips this call when an older CLI runs on a newer stamp. Refresh adds `RefreshResult.needs_rewrite`. It writes `map/files.json` only when no required artefact failed (`dummyindex/context/build/enriched_refresh.py`, new `tests/context/build/test_update_path_refresh.py`). Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_refresh.py tests/context/build/test_enriched_refresh_stamp.py -q`
- [x] T6: `_write_all` uses `write_template_docs`. Prune unused imports (`dummyindex/context/build/runner.py`, new `tests/context/build/test_update_path_full_build.py`). Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_full_build.py tests/context/build/test_runner.py tests/context/build/test_output_hygiene.py -q`

## Wave 4 — upgrade pipeline and incremental rebuild

- [x] T7: `ContextMigration`, empty `CONTEXT_MIGRATIONS`, `pending_migrations`, `UpgradeReport.needs_rewrite`, `STAMP_HELD_WARNING`, `refresh_version_line` after the stamp (`dummyindex/context/build/context_upgrade.py`, new `tests/context/build/test_update_path_upgrade.py`). Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_upgrade.py tests/context/build/test_context_upgrade.py -q`
- [x] T8: a stale stamp skips the quick exit. `rebuild_changed` never moves it (`advance_stamp=not stale`, and the full-build path puts the stamp back). Add `IncrementalResult.stamp_held` (`dummyindex/context/build/incremental.py`, new `tests/context/build/test_update_path_incremental.py`). Rename and flip `test_enriched_changed_rebuild_advances_dummyindex_version` in `tests/context/build/test_incremental.py`. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_incremental.py tests/context/build/test_incremental.py tests/context/build/test_index_repair.py tests/context/test_drift.py tests/context/domains/test_source_docs.py -q`

## Wave 5 — CLI and skill text

- [x] T9: `rebuild --changed` prints `needs rewrite:` notes and the `version stamp held back … dummyindex context upgrade` hint (`dummyindex/context/cli/rebuild.py`, new `tests/context/cli/test_update_path_rebuild_cli.py`). Check: `.venv/Scripts/python -m pytest tests/context/cli/test_update_path_rebuild_cli.py tests/context/cli/test_cli.py tests/context/cli/test_rebuild_migration.py -q`
- [x] T10: update skill matches `version stamp not advanced` and `version stamp held back`, prescribes `dummyindex context upgrade`, explains `needs rewrite:` (`dummyindex/skills/update/SKILL.md`, new `tests/context/build/test_update_path_skill_text.py`). Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_skill_text.py tests/test_skills_doc_hygiene.py -q`

## Wave 6 — lane C sweep

- [x] T11: sweep and lint. Fix new failures in lane C files only. Check: `.venv/Scripts/python -m pytest tests/context/build tests/context/output tests/context/cli/test_cli.py tests/context/cli/test_rebuild_migration.py tests/context/cli/test_init_cli.py tests/context/test_hooks_requirements.py tests/context/test_update_path_hook.py tests/context/cli/test_update_path_rebuild_cli.py tests/context/test_drift.py tests/context/domains/test_source_docs.py tests/test_install.py -q > D:/temp/ctxfix/c-sweep.log 2>&1` shows no failure beyond `D:/temp/ctxfix/baseline-failures.txt` in a lane C file, and `.venv/Scripts/python -m ruff check dummyindex/context/build/upgrade.py dummyindex/context/build/navigation_refresh.py dummyindex/context/hooks_requirements.py dummyindex/context/output/instructions.py dummyindex/context/build/enriched_refresh.py dummyindex/context/build/runner.py dummyindex/context/build/context_upgrade.py dummyindex/context/build/incremental.py dummyindex/context/cli/rebuild.py` is clean.

## Wave 7 — acceptance

- [x] Acceptance: an old-guide, no-ledger tmp repo gets current `HOW_TO_USE.md`, `features/HOW_TO_NAVIGATE.md`, playbooks and `playbooks/ownership.json`. Curated bytes stay equal. A stale stamp survives `rebuild_changed`. Only `upgrade_project` moves it and rewrites the `PROJECT.md` version line. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_refresh.py tests/context/build/test_update_path_incremental.py tests/context/build/test_update_path_upgrade.py -q`
