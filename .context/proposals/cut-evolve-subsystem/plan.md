# Plan — Cut the self-evolving subsystem: delete dummyindex/evolve, its skill and tests; retire installed skill folders; tombstone the evolve verb; unwire closeout learning, probation session block and the Stop observer hook; keep equip patch, shared lesson validator, EvolveError and project_lock

> Find each edit point by symbol name. Write the test first. Test commands use
> `.venv/Scripts/python -m pytest`. Tests use `tmp_path` only. Never run
> `context rebuild`, `reconcile-stamp` or an `evolve` verb against this repo.

## Order

- Wave 1 adds code that nothing calls yet. The suite stays green.
- Wave 2 is the switch. It is one task and one commit, because the suite is red at every midpoint.
- Wave 3 cleans text and leftovers. Its tasks touch disjoint files.
- Wave 4 removes the seams that the switch leaves dead.
- Wave 5 adds the hygiene test that guards the text.
- Wave 6 holds the acceptance checks.

## Tasks

### Wave 1 — additive

1. **Retired skill families.**
   - `dummyindex/skills/__init__.py`: add `RETIRED_SKILLS: tuple[str, ...] = ()` below `SIBLING_SKILLS`.
   - `dummyindex/context/installer/common.py`: re-export it as `_RETIRED_SKILLS`, next to `_SIBLING_SKILLS`.
   - `dummyindex/context/installer/uninstall.py`: extract the per-family loop body of `_remove_skill_family` into one helper. It keeps the parent symlink guard, the alias unlink, the `remove_family` call and the "preserved" report. `_remove_skill_family` calls it for the sibling families and for the retired families.
   - `dummyindex/context/installer/install/orchestrate.py`: in `install`, after the link or reference step, call the helper for each retired family, for the hosts that this install wrote. On install, remove an alias symlink only when `classify_family_link` in `dummyindex/context/installer/link/classify.py` proves that dummyindex owns it. Do not add a second edit point in `family_write.py` or `link_dispatch.py`.
   - `dummyindex/context/installer/link/sweep.py`: `remove_dangling_family_links` also visits the retired labels. Do not add them to `_family_names()`, because install would then link them again.
   - `dummyindex/context/domains/config.py`: `_wired_from_requirements` also hides the names in `RETIRED_SKILLS`. Keep `seed._family_names` unchanged.
   - New `tests/test_install_retired_skills.py` with 5 cases. Each case sets a fake retired label with `monkeypatch`: pristine family removed on install; pristine family removed on uninstall; edited file kept and reported; link mode removes the owned alias and the pristine canonical folder; the dangling-link sweep removes a dangling retired alias.
   - `tests/context/domains/test_config.py`: add one case. A `config.toml` that lists a retired skill gives no wired-skill entry.
2. **Tombstone handler, not wired.**
   - `dummyindex/context/cli/__init__.py`: add `_evolve_removed(args: list[str]) -> int`. It prints `evolve: removed; nothing to do` and returns 0. It has no import. A one-line comment says that the next release removes it with `ContextSubcommand.EVOLVE`.
   - New `tests/context/cli/test_evolve_tombstone.py`: call `_evolve_removed` with `[]` and `["learning", "--next"]`.
3. **Stale managed hook, regression test only.**
   - `tests/context/test_hooks.py`: add a test. The managed Stop entry holds one managed hook (it has the sentinel) whose command is not in the current set, and one user hook. After `install()`, the managed hook is gone and the user hook stays.
   - No code change is expected. `install_hook_entry` in `dummyindex/context/claude_settings.py` already rebuilds the managed entry from the current hooks plus the hooks that have no sentinel.

### Wave 2 — the switch (one task, one commit)

4. **Unwire and delete.** Commit subject: `feat(evolve)!: remove the self-evolving subsystem`. Body line: `BREAKING CHANGE: the evolve verbs, the dummyindex-evolve skill, closeout learning, probation and the Stop observer hook are removed.`
   - `dummyindex/context/cli/__init__.py`: delete `_evolve_run`, `_closeout_learning` and `_probation_block`. Map `ContextSubcommand.EVOLVE` to `_evolve_removed`. Map `MEMORY` to `memory.run`, `BUILD` to `build_loop.run` and `GC` to `gc.run` with no `functools.partial`. Remove the `functools` import if nothing else uses it.
   - `dummyindex/context/hooks.py`: remove the async observer hook (the command that holds `evolve evidence`) from `_STOP_HOOK`.
   - `dummyindex/skills/__init__.py`: remove the `("evolve", "dummyindex-evolve")` row. Set `RETIRED_SKILLS = ("dummyindex-evolve",)`.
   - `pyproject.toml`: remove the `"skills/evolve/*.md"` package-data line.
   - Delete `dummyindex/evolve/`, `dummyindex/skills/evolve/`, `tests/evolve/` and `docs/EVOLUTION.md`. Remove the directories from disk too, with their `__pycache__` folders.
   - `dummyindex/context/cli/help.py`: replace the `evolve harvest …` usage block with one block that starts with `evolve` and says that the verb is removed and prints a notice with exit 0. `usage_for` then returns this block for `evolve --help`.
   - `docs/guide/07-cli.md`: replace the self-improvement section with a short note. The note holds the text `dummyindex context evolve` and says that the verb is removed. It names the leftovers that stay: committed `.context/gc/` history and `~/.dummyindex/evidence.key`. It names `dummyindex context hooks install --global` to refresh a global hook. `docs/COMMANDS.md` needs no edit.
   - Tests with a module-level evolve import:
     - Delete `tests/context/cli/test_closeout_exit_codes.py`. First move any case that does not use the learner into `tests/context/domains/test_closeout.py`.
     - `tests/context/domains/test_closeout.py`: remove the evolve imports and the cases that assert a `receipt["learning"]` state from the real learner. Keep the case that asserts no `learning` key and no `gc/learning` directory.
     - `tests/context/domains/test_closeout_draft.py`, `tests/context/domains/gc/test_delete.py`, `tests/context/domains/test_build_loop.py`, `tests/context/domains/memory/test_memory_cli.py` and `tests/context/shared/test_lesson.py`: remove the evolve imports and the cases that need them.
   - `tests/test_import_boundaries.py`:
     - Remove `evolve` from `TOP_DIRS`. Add `f"{PKG}.evolve"` to `OLD_PREFIXES`. These two rules replace a new test.
     - Remove the evolve entries from `ROOT_PAIRS` and the three evolve parameters of `test_fresh_interpreter_imports_module`.
     - `test_real_tree_has_every_allowed_direction`: remove the three evolve asserts and keep the context-to-shared assert.
     - Update `test_allowed_tree_reports_nothing`, the layout parameter `TOP_DIRS - {"evolve"}` and the synthetic cases that expect a `ROOT_PAIRS` stale line or an evolve-layer result.
   - `tests/context/test_hooks.py`: delete the `evolve evidence` observer section. In `test_install_idempotent_with_gate`, the Stop hook count changes from 3 to 2. Point the Wave 1 regression test at the real old observer command.
   - `tests/test_install_ownership.py`: remove the `("evolve", "replay-protocol.md")` companion example.
   - `tests/context/cli/test_evolve_tombstone.py`: add `dispatch` cases. `["evolve"]` and `["evolve", "learning", "--next"]` return 0 and print the tombstone line. `["evolve", "--help"]` returns 0 and prints text that holds `evolve` and `removed`.
   - `tests/data/skill-budget.txt` and `tests/data/repo-style-budget.txt`: remove the `dummyindex/skills/evolve/` rows.
   - Keep `tests/context/domains/equip/test_equip_evolve.py`. It tests the `equip patch` seam.

### Wave 3 — text and leftovers (disjoint files)

5. `dummyindex/skills/build/SKILL.md`: replace the step that runs `dummyindex context evolve learning --next` with the lesson habit: if the closeout verified one reusable lesson, show the user the diff to the matching `.context/conventions/*.md` file and ask; apply it only after approval. Keep the text about the `equip patch` learning step. The new text is shorter than the old text and follows the style rules. Do not edit `tests/data/skill-budget.txt`; a shorter file passes the ratchet.
6. `dummyindex/skills/gc/SKILL.md`: replace the step that processes a queued learning event with the same lesson habit. Do not edit the budget file.
7. `dummyindex/skills/audit/SKILL.md` and `dummyindex/skills/audit/closeout.md`: rewrite section 5 as the lesson habit. Remove the `learning_reflection` field list and the learning status list. In the recipe, the input holds only `discarded`, and the manifest has no `learning_reflection`. Update the recipe cases in `tests/context/domains/test_closeout.py` that build the input with a `learning_reflection` key. Do not edit the budget file.
8. `dummyindex/context/output/instructions.py`: change the `gc/evolution.jsonl` row to say that these files are inert history of the removed evolve loop and are safe to delete. Update `tests/context/output/test_instructions.py`. Do not edit `.context/HOW_TO_USE.md` directly.
9. `dummyindex/context/build/upgrade.py`: add a predicate `_is_scratch` that returns `True`. Add `RetiredPath` entries for `cache/evolution`, `cache/native` and `cache/evidence-sources.json` with that predicate. Use the version rule in spec decision 8. Add one test to `tests/context/build/test_upgrade.py`: all three paths go, and nothing appears under `_doc_backups/`.
10. Docs.
    - `docs/reference/01-conventions.md`: remove the evolve layer from the tree listing in section 1, from the layer table, the import table and the "Composition root" and "Evolve CLI verbs" exceptions in section 2, and from the later mentions.
    - `docs/guide/closeout.md`: remove the learning step.
    - Keep the equip wording in `docs/guide/01-purpose.md`, `08-skill.md`, `09-lifecycle.md` and `11-roadmap.md`.

### Wave 4 — dead seams (disjoint files)

11. **Closeout seam and shared layer.**
    - `dummyindex/context/domains/proposals/closeout.py`: remove the `after_closeout` parameters, `learning_exit_code`, `learning_line`, `failed_record_path` and the `LearningStatus` import. Remove the `learning_reflection` validation; the key is ignored.
    - `dummyindex/context/cli/gc.py` and `dummyindex/context/cli/build_loop/dispatch.py`: remove the `after_closeout` parameters, the `learning:` output line and the learning exit code.
    - `dummyindex/context/cli/help.py`: remove "1 only for a failed learning state" from the `gc closeout` text.
    - `dummyindex/context/shared/lesson/`: remove `rules.py`, `lesson_to_delta`, `LessonDelta`, `DeltaOp`, `LearningStatus` and the `rules_in` and `MappingProxyType` imports in `models.py`. Update the exports and the docstring in `__init__.py`. Keep `validate_lesson`; `equip/lifecycle/library.py` uses it. Run `grep` for each symbol first.
    - `dummyindex/context/shared/guard.py`: `project_lock` allows only `evolve.lock`. Update the docstrings in `guard.py`, `atomic_io.py` and `shared/__init__.py` that name the evolve layer. Keep the lock name and the error message.
    - Tests: `tests/context/domains/test_closeout.py` (remove the invalid-reflection case; add the case from the spec), `tests/context/domains/test_closeout_draft.py`, `tests/context/domains/test_buildloop_fix_round.py` and `tests/context/domains/test_proposals_deferred_closeout.py` (drop the `after_closeout=None` keyword), `tests/context/shared/test_lesson.py`.
12. **Memory seam.** `dummyindex/context/cli/memory.py`: remove the `session_block` parameter and `_print_probation`. Update `tests/context/domains/memory/test_memory_cli.py`: `memory session-start` output holds no `probation` text.

### Wave 5 — text guard

13. `tests/test_skills_doc_hygiene.py`: add `test_no_doc_names_a_removed_evolve_verb`. No `*.md` file under `dummyindex/skills/` or `docs/`, except `docs/guide/07-cli.md`, holds `dummyindex.evolve`, `dummyindex-evolve`, or `evolve` followed by `learning`, `harvest`, `attribute`, `probation` or `evidence`. The test goes with the tombstone in the next release.
### Wave 6 — acceptance

14. Run each acceptance item in the spec. The full-suite check mirrors the CI command, which runs in about 260 s. If a local run passes the default check timeout of 600 s, pass `--check-timeout 1800`.

This repo keeps its own committed evolve history (spec decision 11). No task deletes it.

## Reused symbols

| Symbol | Where | Use |
|---|---|---|
| `_remove_skill_family` (loop body), `_remove_dangling_references` | `dummyindex/context/installer/uninstall.py` | One shared helper for a retired family |
| `remove_family`, `read_manifest` | `dummyindex/context/installer/ownership.py` | Remove files that match a recorded hash; keep edits |
| `classify_family_link` | `dummyindex/context/installer/link/classify.py` | Prove alias ownership on install |
| `remove_dangling_family_links` | `dummyindex/context/installer/link/sweep.py` | Sweep a dangling retired alias |
| `_wired_from_requirements` | `dummyindex/context/domains/config.py` | Hide retired skill names |
| `RetiredPath`, `RETIRED_CONTEXT_PATHS`, `retire_paths` | `dummyindex/context/build/upgrade.py` | Remove the local evolve cache |
| `install_hook_entry` | `dummyindex/context/claude_settings.py` | Already drops a stale managed hook |
| `usage_for`, `dispatch` | `dummyindex/context/cli/help.py`, `dummyindex/context/cli/__init__.py` | `evolve --help` prints the usage block |
| `TOP_DIRS`, `OLD_PREFIXES` | `tests/test_import_boundaries.py` | Existing rules reject the removed layer |
| `validate_lesson` | `dummyindex/context/shared/lesson` | Stays for `equip/lifecycle/library.py` |

## Risks

- **Other session.** `fix/context-autonomy` edits `gc.py`, `help.py`, `build_loop/dispatch.py`, the `build` and `gc` skills and `07-cli.md`. Build after that work lands.
- **Budget ratchets.** Skill text cannot grow. Tasks 5 to 7 only remove or shorten text, and they do not edit the budget files.
- **Doc-sync tests.** Every `ContextSubcommand` must start a usage line in the help text, and `07-cli.md` must hold `dummyindex context <name>`. The tombstone usage block and the guide note satisfy that.
- **Installs with no manifest.** `remove_family` removes legacy files only when the version stamp matches `LEGACY_VERSION`. Other files stay and are reported.
- **Stranded run.** Do not run `evolve apply` or `evolve promote` on `learning-0b8ce7d2c87d70a7833d` before the switch.

## Critique outcome

One reviewer (reuse and architecture) and two reviews by the planner (risk, testability). 0 blockers, 6 high, 5 medium, 5 low. All high and medium findings are in this plan. Changed: `--help` contract, retired-skill design (one helper, link sweep, wired-skill filter), the Wave 2 test list, the `01-conventions.md` scope, the acceptance grep, the Wave 4 symbol list, `cache/native`. Left out: a backup of the retired cache paths (the reviewer preferred `_never_generated`; this plan deletes scratch with no backup).
