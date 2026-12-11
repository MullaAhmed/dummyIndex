# Checklist — Cut the self-evolving subsystem: delete dummyindex/evolve, its skill and tests; retire installed skill folders; tombstone the evolve verb; unwire closeout learning, probation session block and the Stop observer hook; keep equip patch, shared lesson validator, EvolveError and project_lock

> Each item is one task of `plan.md`. Follow that task exactly, test first.
> Tick `- [x]` only after its check command passes. Tests use `tmp_path`
> only. Never run `context rebuild`, `reconcile-stamp` or an `evolve` verb
> against this repo. Build branch: `feat/cut-evolve-subsystem`, based on
> commit `d30d794` of `fix/context-autonomy`, in its own worktree.
> The full-suite checks (Task 4 and the last item) mirror the CI command. CI runs it in about 260 s. A local Windows run takes about 24 min, so pass `--check-timeout 1800`.
> At the closeout of this proposal, submit no `learning_reflection`. The CLI that runs the build can still hold the learner.

## Wave 1 — additive, nothing wired

- [x] Task 1: add `RETIRED_SKILLS = ()` in `dummyindex/skills/__init__.py` and `_RETIRED_SKILLS` in `dummyindex/context/installer/common.py`. Extract one per-family helper from `_remove_skill_family` in `dummyindex/context/installer/uninstall.py`. Call it for retired families from uninstall and from `install` in `dummyindex/context/installer/install/orchestrate.py` (alias only when `classify_family_link` proves ownership). Make `remove_dangling_family_links` in `dummyindex/context/installer/link/sweep.py` visit retired labels. Make `_wired_from_requirements` in `dummyindex/context/domains/config.py` hide retired names. Add `tests/test_install_retired_skills.py` (5 cases) and one case in `tests/context/domains/test_config.py` — via agent:python-implementer <!-- check: .venv/Scripts/python -m pytest tests/test_install_retired_skills.py tests/context/domains/test_config.py tests/test_install_ownership.py -q -->
- [x] Task 2: add `_evolve_removed(args)` in `dummyindex/context/cli/__init__.py` (prints `evolve: removed; nothing to do`, returns 0, no import, not wired) with new `tests/context/cli/test_evolve_tombstone.py` — via agent:python-implementer <!-- check: .venv/Scripts/python -m pytest tests/context/cli/test_evolve_tombstone.py -q -->
- [x] Task 3: add a regression test in `tests/context/test_hooks.py`: `install()` drops a managed Stop hook that is not in the current set and keeps a user hook. No code change is expected — via agent:python-tester <!-- check: .venv/Scripts/python -m pytest tests/context/test_hooks.py -q -->

## Wave 2 — the switch

- [x] Task 4: in one commit (`feat(evolve)!: remove the self-evolving subsystem`), unwire `dummyindex/context/cli/__init__.py` (tombstone on `EVOLVE`; no `functools.partial` on `MEMORY`, `BUILD`, `GC`), remove the observer hook from `_STOP_HOOK` in `dummyindex/context/hooks.py`, move `dummyindex-evolve` to `RETIRED_SKILLS`, remove the `skills/evolve` line in `pyproject.toml`, delete `dummyindex/evolve/`, `dummyindex/skills/evolve/`, `tests/evolve/` and `docs/EVOLUTION.md`, replace the `evolve` usage block in `dummyindex/context/cli/help.py`, replace the self-improvement section in `docs/guide/07-cli.md`, and make every test edit that plan Task 4 lists (`tests/test_import_boundaries.py`, `tests/context/test_hooks.py`, the six files with a module-level evolve import, `tests/test_install_ownership.py`, the tombstone `dispatch` cases, both budget files) — via agent:python-implementer <!-- check: .venv/Scripts/python -m pytest tests/ -q --tb=short -->

## Wave 3 — text and leftovers

- [x] Task 5: in `dummyindex/skills/build/SKILL.md`, replace the `evolve learning --next` step with the lesson habit (show the convention diff, ask the user, apply after approval). Keep the `equip patch` text. Do not edit the budget files — via agent:dummyindex-docs-specialist <!-- check: .venv/Scripts/python -m pytest tests/test_skills_doc_hygiene.py tests/test_repo_doc_style.py tests/test_skills_build_autonomy.py -q -->
- [x] Task 6: in `dummyindex/skills/gc/SKILL.md`, replace the queued learning event step with the lesson habit. Do not edit the budget files — via agent:dummyindex-docs-specialist <!-- check: .venv/Scripts/python -m pytest tests/test_skills_doc_hygiene.py tests/test_repo_doc_style.py -q -->
- [x] Task 7: in `dummyindex/skills/audit/SKILL.md` and `dummyindex/skills/audit/closeout.md`, rewrite section 5 as the lesson habit and remove `learning_reflection` from the recipe. Update the recipe cases in `tests/context/domains/test_closeout.py` — via agent:dummyindex-docs-specialist <!-- check: .venv/Scripts/python -m pytest tests/context/domains/test_closeout.py tests/test_skills_doc_hygiene.py tests/test_repo_doc_style.py tests/test_install_ownership.py -q -->
- [x] Task 8: in `dummyindex/context/output/instructions.py`, change the `gc/evolution.jsonl` row to inert-history wording and update `tests/context/output/test_instructions.py` — via agent:python-implementer <!-- check: .venv/Scripts/python -m pytest tests/context/output -q -->
- [x] Task 9: in `dummyindex/context/build/upgrade.py`, add `_is_scratch` and `RetiredPath` entries for `cache/evolution`, `cache/native` and `cache/evidence-sources.json`, with one test in `tests/context/build/test_upgrade.py` (all three removed, nothing under `_doc_backups/`) — via agent:python-implementer <!-- check: .venv/Scripts/python -m pytest tests/context/build/test_upgrade.py tests/context/build/test_context_upgrade.py -q -->
- [x] Task 10: remove the evolve layer from `docs/reference/01-conventions.md` (sections 1 and 2 and the later mentions) and the learning step from `docs/guide/closeout.md`. Keep the equip wording in the other guides — via agent:dummyindex-docs-specialist <!-- check: .venv/Scripts/python -m pytest tests/test_repo_doc_style.py tests/context/cli/test_cli_doc_sync.py -q -->

## Wave 4 — dead seams

- [x] Task 11: remove the closeout learning seam (`after_closeout`, `learning_exit_code`, `learning_line`, `failed_record_path`, the `learning_reflection` validation) from `dummyindex/context/domains/proposals/closeout.py`, `dummyindex/context/cli/gc.py` and `dummyindex/context/cli/build_loop/dispatch.py`. Fix the `gc closeout` text in `dummyindex/context/cli/help.py`. Remove the dead symbols in `dummyindex/context/shared/lesson/` (keep `validate_lesson`). Trim the lock names and docstrings in `dummyindex/context/shared/`. Update the five test files that plan Task 11 lists — via agent:python-implementer <!-- check: .venv/Scripts/python -m pytest tests/context/domains/test_closeout.py tests/context/domains/test_closeout_draft.py tests/context/domains/test_buildloop_fix_round.py tests/context/domains/test_proposals_deferred_closeout.py tests/context/shared/test_lesson.py tests/context/domains/test_build_loop.py tests/context/domains/gc tests/context/cli -q -->
- [x] Task 12: remove the `session_block` parameter and `_print_probation` from `dummyindex/context/cli/memory.py` and update `tests/context/domains/memory/test_memory_cli.py` — via agent:python-implementer <!-- check: .venv/Scripts/python -m pytest tests/context/domains/memory -q -->

## Wave 5 — text guard

- [x] Task 13: add `test_no_doc_names_a_removed_evolve_verb` to `tests/test_skills_doc_hygiene.py`: no `*.md` file under `dummyindex/skills/` or `docs/`, except `docs/guide/07-cli.md`, holds `dummyindex.evolve`, `dummyindex-evolve`, or `evolve` followed by `learning`, `harvest`, `attribute`, `probation` or `evidence` — via agent:python-tester <!-- check: .venv/Scripts/python -m pytest tests/test_skills_doc_hygiene.py -q -->

## Wave 6 — acceptance

- [x] Acceptance: the removed layer is rejected. `TOP_DIRS` has no `evolve`, `OLD_PREFIXES` holds `dummyindex.evolve`, and the deleted paths hold no tracked file <!-- check: .venv/Scripts/python -m pytest tests/test_import_boundaries.py -q -->
- [x] Acceptance: the tombstone, closeout, stale-hook, retired-skill, wired-skill, upgrade and memory cases pass <!-- check: .venv/Scripts/python -m pytest tests/context/cli/test_evolve_tombstone.py tests/context/domains/test_closeout.py tests/context/test_hooks.py tests/test_install_retired_skills.py tests/context/domains/test_config.py tests/context/build/test_upgrade.py tests/context/domains/memory -q -->
- [x] Acceptance: the doc-sync, help, hygiene and style ratchets pass, and the budget files show only removed rows <!-- check: .venv/Scripts/python -m pytest tests/context/cli/test_cli_doc_sync.py tests/context/cli/test_subcommand_help.py tests/test_skills_doc_hygiene.py tests/test_repo_doc_style.py -q -->
- [x] Acceptance: the full suite passes <!-- check: .venv/Scripts/python -m pytest tests/ -q --tb=short -->
