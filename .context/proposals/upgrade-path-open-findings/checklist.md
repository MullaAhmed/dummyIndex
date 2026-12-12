# Checklist — Close the open upgrade-path audit findings: cache collision, legacy ownership, junctions, update flow, bloat

> `plan.md` defines each task. `spec.md` holds the decisions. Write the named test first. Tick `- [x]` only after the check passes.

## Wave 1 — independent files

- [ ] T1 F2: path-bound cache entry name and `entry_path`, with the two test helpers on it — via agent:python-implementer <!-- task:T1 --> <!-- check: .venv/Scripts/python -m pytest tests/context/pipeline/io/test_cache.py::test_identical_files_keep_own_source_file_cold_and_warm tests/context/pipeline/io/test_cache.py tests/context/pipeline/test_cache_prune.py -q -->
- [ ] T2 F11, F18: emptied folders, CRLF match, stampless `tokens.md` in `installer/ownership.py` — via agent:python-implementer <!-- task:T2 --> <!-- check: .venv/Scripts/python -m pytest tests/test_install_ownership.py::test_sync_removes_emptied_dirs tests/test_install_ownership.py::test_crlf_and_old_tokens_proven tests/test_install_ownership.py -q -->
- [ ] T3 F8, F10, F15: `installed_version()`, neutral shadow warning, unknown config keys stay — via agent:python-implementer <!-- task:T3 --> <!-- check: .venv/Scripts/python -m pytest tests/test_versioning.py::test_installed_version_source_checkout tests/context/domains/test_config.py::test_write_config_keeps_unknown_keys tests/context/cli/test_check_versions.py::test_one_binary_two_spellings_is_no_shadow tests/context/cli/test_check_versions.py::test_repo_binary_hides_later_binary tests/context/cli/test_check_versions.py -q -->
- [ ] T4 B2, F16: one tree serializer with `indent=0` for three writers, plus `coverage.json` — via agent:python-implementer <!-- task:T4 --> <!-- check: .venv/Scripts/python -m pytest tests/context/build/test_tree_compact.py tests/context/build/test_tree.py -q -->
- [ ] T5 F16: unique temporary files in four modules, and a planted `<name>.tmp` file survives each writer — via agent:python-implementer <!-- task:T5 --> <!-- check: .venv/Scripts/python -m pytest tests/context/shared/test_unique_tmp.py -q -->
- [ ] T6 B5: hide `now.md` entries older than 30 days, limit the drift report lists — via agent:python-implementer <!-- task:T6 --> <!-- check: .venv/Scripts/python -m pytest tests/context/domains/memory/test_memory.py::test_session_start_hides_old_entries tests/context/test_drift.py::test_render_limits tests/context/domains/memory/test_memory.py tests/context/test_drift.py -q -->
- [ ] T7 B4: the per-turn reminder passes the policy invariants — via agent:python-implementer <!-- task:T7 --> <!-- check: .venv/Scripts/python -m pytest tests/context/cli/test_cli_doc_sync_policy_canary.py::test_turn_reminder_keeps_policy_invariants -q -->
- [ ] T8 B6, B8: `HOW_TO_USE.md` at 8,000 bytes or less with no lost fact, flow text and two playbooks gated — via agent:python-implementer <!-- task:T8 --> <!-- check: .venv/Scripts/python -m pytest tests/context/output/test_template_size.py tests/context/output/test_instructions.py tests/context/output/test_update_path_templates.py tests/context/output/test_template_style.py tests/context/cli/test_ingest_command.py tests/context/build/test_update_path_full_build.py -q -->
- [ ] T9 B8, F16: `INDEX.md` counts undescribed files, a merge omits an unedited stub — via agent:python-implementer <!-- task:T9 --> <!-- check: .venv/Scripts/python -m pytest tests/context/output/test_docs.py::test_index_md_counts_undescribed tests/context/domains/features/test_features.py::test_merge_omits_unedited_stub tests/context/output/test_docs.py tests/context/output/test_refresh_indexes.py -q -->

## Wave 2 — build order and links

- [ ] T10 F14, F6: failed writes hold the stamp on `build_all` and `init`, curated tree fields survive, `--full` discards them — via agent:python-implementer <!-- task:T10 --> <!-- check: .venv/Scripts/python -m pytest tests/context/build/test_full_build_preserve.py tests/context/build/test_runner.py tests/context/build/test_incremental.py tests/context/build/test_update_path_full_build.py tests/context/build/test_enriched_refresh_stamp.py -q -->
- [ ] T11 F5: `is_link` at each installer link test, junction branch in `classify.py`, fake `is_link` tests — via agent:python-implementer <!-- task:T11 --> <!-- check: .venv/Scripts/python -m pytest tests/test_install_junction.py tests/test_install_link.py tests/test_install_link_primitives.py tests/test_install_repair.py -q -->

## Wave 3 — adopt and lock

- [ ] T12 F3: `install --adopt` with the backup, downgrade, link and commands rules, plus docs — via agent:python-implementer <!-- task:T12 --> <!-- check: .venv/Scripts/python -m pytest tests/test_install_adopt.py tests/test_install.py tests/test_install_ownership.py -q -->
- [ ] T13 F16: all three `rebuild` forms take the lock, a held lock exits 1 — via agent:python-implementer <!-- task:T13 --> <!-- check: .venv/Scripts/python -m pytest tests/context/build/test_rebuild_lock.py tests/context/build/test_context_upgrade.py -q -->

## Wave 4 — registration and update skill

- [ ] T14 F19: marked block, old block replaced, edited block kept, uninstall, list from `SIBLING_SKILLS` — via agent:python-implementer <!-- task:T14 --> <!-- check: .venv/Scripts/python -m pytest tests/test_install_registration.py tests/test_install.py tests/context/output/test_agents_md.py -q -->
- [ ] T15 F9: the update skill keeps one binary and names `--adopt` — via agent:python-implementer <!-- task:T15 --> <!-- check: .venv/Scripts/python -m pytest tests/test_skills_update_binary.py tests/context/cli/test_update_skill_doc.py tests/test_skills_doc_hygiene.py -q -->

## Wave 5 — close

- [ ] T16 `CHANGELOG.md` entries, then `ruff` passes on the whole repo — via agent:python-implementer <!-- task:T16 --> <!-- check: .venv/Scripts/python -m ruff check . -->
- [ ] Acceptance: style and budget ratchets pass <!-- task:A1 --> <!-- check: .venv/Scripts/python -m dummyindex context check --style -->
- [ ] Acceptance: the test folders of this proposal pass together <!-- task:A2 --> <!-- check: .venv/Scripts/python -m pytest tests/context/pipeline tests/context/output tests/context/domains/memory tests/test_install.py tests/test_install_adopt.py tests/test_install_junction.py tests/test_install_link.py tests/test_install_ownership.py tests/test_install_registration.py tests/test_install_repair.py tests/test_versioning.py -q -->
