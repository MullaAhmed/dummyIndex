# Spec — Cut the self-evolving subsystem: delete dummyindex/evolve, its skill and tests; retire installed skill folders; tombstone the evolve verb; unwire closeout learning, probation session block and the Stop observer hook; keep equip patch, shared lesson validator, EvolveError and project_lock

## Intent

The self-evolving subsystem has no adopted output. Audit `evolve-keep-or-cut` (2026-12-11) found 0 promoted rules, 0 managed rule blocks and 0 measured gains. It ruled a full cut.

The subsystem costs every user and the maintainer:

- 8,177 Python lines (9.8% of the package), 401 skill lines, 289 test cases and 103.5 s of test time.
- A Stop hook that scans transcripts after every turn. The installer writes it with no opt-in.
- A SessionStart block that was injected 399 times and acted on 0 times.
- A closeout path that can write a model-written rule into a convention file with no approval.

This proposal removes the subsystem completely and safely. It keeps the parts that have real use. It keeps the lesson habit as skill text, with user approval and no code.

## Decisions

1. **Full cut.** Delete `dummyindex/evolve/`, `dummyindex/skills/evolve/` and `tests/evolve/`.
2. **Tombstone verb for one release.** `ContextSubcommand.EVOLVE` stays. Its handler prints one line and exits 0 for all arguments. Old installed `build` and `gc` skill text and old global Stop hooks still call the verb. The doc-sync tests need every enum member in the help text and in the CLI guide, so the tombstone has one usage block and one guide line. The release after this one removes the enum member, the handler, the usage block and the guide line. A comment on the handler says so.
3. **Retired skills.** A new tuple `RETIRED_SKILLS` in `dummyindex/skills/__init__.py` names `dummyindex-evolve`.
   - Install, uninstall and the dangling-link sweep remove a retired family. They use one shared helper, extracted from `_remove_skill_family`.
   - `ownership.remove_family` removes only files that match a recorded hash. It keeps edited files and unknown files.
   - On install, an alias symlink is removed only when `classify_family_link` proves that dummyindex owns it.
   - Install runs the cleanup for the hosts that it wrote, after their write succeeded.
   - The fingerprint entry in `legacy_fingerprints.py` stays, because it proves ownership of installs that have no manifest.
   - A `config.toml` that still lists `dummyindex-evolve` must not turn it into a wired skill that needs the user. `_wired_from_requirements` hides retired names.
4. **`learning_reflection` manifest key.** Closeout accepts the key and ignores its value. It prints no notice. After Wave 4 it does not validate the value, so an old installed skill cannot fail a closeout with it.
5. **Names stay.** `EvolveError`, `project_lock`, the default lock name `evolve.lock` and the message `another evolve writer is active` keep their names. `buildloop/checklist.py` matches that message.
6. **User data.**
   - `.context/cache/evolution/`, `.context/cache/native/` and `.context/cache/evidence-sources.json` become `RetiredPath` entries. `context upgrade` removes them with no backup. `cache/` is local scratch, and the native snapshots can be large.
   - Committed history stays and is inert: `.context/gc/evolution.jsonl`, `gc/evolve/`, `gc/learning/`, `gc/evidence.json`.
   - `~/.dummyindex/evidence.key` stays. It is outside `.context/`. The CLI guide names it.
7. **Lesson habit.** The `build`, `gc` and `audit` skills replace the closeout-learning steps with this rule: if a closeout verified one reusable lesson, show the user the diff to the convention file and ask. Apply it only after approval.
8. **`retired_in` version.** Use the `pyproject.toml` version if no tag `v<version>` exists at build time. Otherwise use the next minor version.
9. **Curated context.** The closing reconcile loop of the build removes `.context/features/{evolution,observe,probation}`. Its prune step runs `dummyindex context features-remove --feature <id>` for a feature whose files are all gone. No bare rebuild. The `lesson` feature stays.
   - **Open gap.** `.context/conventions/folder-organization.md` lists `evolve/` as a top-level package. The reconcile procedure does not name convention files, so the loop may leave that line. If it does, correct it through the conventions step of the council, not with a direct edit.
10. **Release note.** The switch commit uses the subject `feat(evolve)!: remove the self-evolving subsystem` and a `BREAKING CHANGE:` body line. `scripts/release.py` writes `CHANGELOG.md` from it. No hand edit.
11. **Evolve state of this repo.** This repo keeps its committed evolve history (`.context/gc/evolve/`, `.context/gc/learning/`, `.context/gc/evolution.jsonl`) as inert files, the same as a user repo. After the switch no verb can read or promote the stranded run. The owner can delete these files at any time.

## Contracts

**CLI**

- `dummyindex context evolve <arguments>` prints `evolve: removed; nothing to do` on stdout and exits 0. The handler imports nothing from a deleted module.
- `dummyindex context evolve --help` and `-h` exit 0 and print the usage block for `evolve`. `dispatch` prints `usage_for(sub)` before it calls a handler, so the handler does not see these flags. The usage block starts with `evolve` and says that the verb is removed.
- `docs/guide/07-cli.md` holds the text `dummyindex context evolve` in a note that says the verb is removed.
- `dummyindex context gc closeout` and the build closeout run no learning callback. After Wave 4 they print no `learning:` line and never exit 1 for a learning state. Exit 2 on error stays.
- `dummyindex context memory session-start` prints no probation block.

**Hooks**

- The managed Stop hook set has no `evolve evidence` entry.
- `hooks.install()` on a settings file that holds the old managed observer entry removes that entry and keeps user hooks.

**Installer**

- `SIBLING_SKILLS` has no `evolve` row. `RETIRED_SKILLS == ("dummyindex-evolve",)`.
- Install and uninstall, in copy mode and in link mode, remove a pristine `dummyindex-evolve` family under `.claude/skills` and `.agents/skills`. They keep a file that the user edited and report it.
- `remove_dangling_family_links` removes a dangling alias of a retired family. `_family_names()` does not list retired names, so install never links them again.
- A committed `config.toml` row for `dummyindex-evolve` gives no wired-skill entry.

**Upgrade**

- `RETIRED_CONTEXT_PATHS` holds `cache/evolution`, `cache/native` and `cache/evidence-sources.json`.

**Survivors (no behavior change)**

- `dummyindex/context/domains/equip/lifecycle/evolve.py` and the `equip patch` verb.
- `validate_lesson` in `dummyindex/context/shared/lesson`, used by `equip/lifecycle/library.py`.
- `EvolveError` in `dummyindex/context/shared/errors.py` and `project_lock` in `dummyindex/context/shared/guard.py`.

**Generated text**

- The `HOW_TO_USE.md` row for `gc/evolution.jsonl` comes from `dummyindex/context/output/instructions.py`. The row then says that these files are inert history of a removed feature.

**Skill text**

- No skill tells an agent to run `evolve learning`, to send a `learning_reflection`, or to process a learning event.
- Skill word budgets and style budgets do not grow.

## Non-goals

- No port of the source-hash staleness check to reconcile.
- No new learning mechanism.
- No deletion of committed evolve history in user repos.
- No removal of the tombstone verb in this change.
- No rename of `EvolveError`, `project_lock` or the lock file.
- No hand edit of `.context/` or `CHANGELOG.md`.
- No promotion of the stranded run `learning-0b8ce7d2c87d70a7833d`, and no addition of the `tree-node-stub-contract` rule.

## Preconditions

- Build on a new branch from the default branch, after the work on `fix/context-autonomy` lands. That work edits files that this cut touches: `context/cli/gc.py`, `context/cli/help.py`, `context/cli/build_loop/dispatch.py`, the `build` and `gc` skills and `docs/guide/07-cli.md`.
- Find each edit point by symbol name. Line numbers in the audit are stale.

## Acceptance

- [ ] `git ls-files dummyindex/evolve dummyindex/skills/evolve tests/evolve docs/EVOLUTION.md` prints nothing, `find dummyindex/evolve dummyindex/skills/evolve tests/evolve -name "*.py" -o -name "*.md"` prints nothing, and `grep -n "skills/evolve" pyproject.toml` prints nothing.
- [ ] The boundary rules in `tests/test_import_boundaries.py` reject the old layer: `TOP_DIRS` has no `evolve`, and `OLD_PREFIXES` holds `dummyindex.evolve`. `pytest tests/test_import_boundaries.py -q` passes.
- [ ] A hygiene test in `tests/test_skills_doc_hygiene.py` passes: no `*.md` file under `dummyindex/skills/` or `docs/`, except `docs/guide/07-cli.md`, holds `dummyindex.evolve`, `dummyindex-evolve`, or `evolve` followed by `learning`, `harvest`, `attribute`, `probation` or `evidence`.
- [ ] `tests/context/cli/test_evolve_tombstone.py` passes: `dispatch(["evolve"])` and `dispatch(["evolve", "learning", "--next"])` each return 0 and print `evolve: removed; nothing to do`; `dispatch(["evolve", "--help"])` returns 0 and prints text that holds `evolve` and `removed`.
- [ ] A closeout test passes: a manifest whose `learning_reflection` value is not a valid lesson closes with exit 0, the receipt has no `learning` key, and no file appears under `.context/gc/learning/`.
- [ ] A hooks test passes: `install()` over settings that hold the old managed `evolve evidence` Stop hook removes it and keeps a user hook in the same entry.
- [ ] `tests/test_install_retired_skills.py` passes its 5 cases: pristine family removed on install; pristine family removed on uninstall; edited file kept and reported; link mode removes the owned `.claude/skills` alias and the pristine `.agents/skills` folder; the dangling-link sweep removes a dangling retired alias.
- [ ] A config test passes: a `config.toml` that lists `dummyindex-evolve` gives no wired-skill entry.
- [ ] An upgrade test passes: `retire_paths` on a `.context/` that holds `cache/evolution/ledger.json`, `cache/native/x/snapshot` and `cache/evidence-sources.json` removes all three and writes nothing under `_doc_backups/`.
- [ ] A memory CLI test passes: `memory session-start` output holds no `probation` text.
- [ ] `pytest tests/context/cli/test_cli_doc_sync.py tests/context/cli/test_subcommand_help.py tests/test_skills_doc_hygiene.py tests/test_repo_doc_style.py -q` passes, and `git diff` shows no raised number in `tests/data/skill-budget.txt` or `tests/data/repo-style-budget.txt`.
- [ ] The full suite passes: `.venv/Scripts/python -m pytest -q` exits 0.

<!-- dummyindex:consistency:begin -->
## Consistency

**Related features:**

- `equip`
- `index-lifecycle`

**Conventions to honor:**

- `conventions/coding-practices.md`
- `conventions/data-access.md`
- `conventions/folder-organization.md`
- `conventions/naming.md`
- `conventions/testing.md`

<!-- dummyindex:consistency:end -->
