# Plan — Lane C update path: non-destructive upgrade rewrites template-owned docs, stamp moves last, version-keyed migrations, visible failures

Source paths are relative to `dummyindex/context/` unless they start with `tests/` or `dummyindex/`. Spec contracts C1–C8 are in `spec.md`.

## Rules for every task

- TDD: write the new test file first, run it, see it fail, then change the source until it passes.
- Run commands from the repo root `D:\Projects\dummyindex` with the repo venv: `.venv/Scripts/python -m pytest …`, `.venv/Scripts/python -m ruff check …`.
- Tests use `tmp_path` only. Never run `rebuild`, `upgrade`, `install` or `build_all` against this repo's own `.context/`.
- Mark every test `@pytest.mark.unit` or `@pytest.mark.integration` (`--strict-markers`).
- In a new test module, import `dummyindex.context.build` before `dummyindex.context.output.instructions`. The other order raises a circular `ImportError`.
- Code comments say why, not what. Keep them short.
- Commit only your task's paths: `git add <paths>` then `git commit -m "<msg>" -- <paths>`. English caveman conventional commit. No `Co-Authored-By`.
- Items of one wave run in parallel in the same worktree. A check can fail with an `ImportError` or `SyntaxError` in a file that another item of your wave edits. Then wait and run the check again. Do not edit that file.

Shared test helpers (copy into each new test module that needs them. Do not import across test modules):

```python
def _tiny_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/main.py").write_text("def old():\n    return 1\n", encoding="utf-8")
    build_all(root)  # from dummyindex.context.build.runner
    return root

def _make_curated(root: Path) -> None:
    (root / ".context/features").mkdir(parents=True, exist_ok=True)
    (root / ".context/features/INDEX.json").write_text(
        '{"features": [{"feature_id": "curated", "confidence": "INFERRED"}]}\n',
        encoding="utf-8",
    )

def _set_stamp(root: Path, version: str) -> None:
    path = root / ".context/meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    meta["dummyindex_version"] = version
    path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
```

## Wave 1 — leaf modules

### T1. `build/upgrade.py`: fix command + linguist paths (C7, C8)

1. New test `tests/context/build/test_update_path_gitattributes.py`:
   - `linguist_generated_paths()` returns `("tree.json", "map/files.json", "map/symbols.json", "features/symbol-graph.json", "features/symbol-graph.parts/*.json", "coverage.json", "features/graph.json", "features/graph.html")`.
   - `format_migration_report(LayoutMigration(), (("a", "e"),))[0]` contains `version stamp not advanced` and `` `dummyindex context upgrade` ``.
2. In `build/upgrade.py`:
   - set `_STAMP_FIX_COMMAND = "dummyindex context upgrade"`.
   - add below `_MANAGED_GITATTRIBUTES_RULES`:
     ```python
     def linguist_generated_paths() -> tuple[str, ...]:
         """Paths the managed .gitattributes marks generated; HOW_TO_USE renders from it."""
         return tuple(rule.split()[0] for rule in _MANAGED_GITATTRIBUTES_RULES)
     ```
3. Update the expected last line in `tests/context/build/test_upgrade.py:561-564` to end with `` "`dummyindex context upgrade`" ``.
4. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_gitattributes.py tests/context/build/test_upgrade.py -q`

### T2. `build/navigation_refresh.py`: drop dead sections + version line (C6)

1. New test `tests/context/build/test_update_path_summaries.py` (unit, white-box import of `_refresh_sections`):
   - old file `# p\n\n_Version 1.0_\n\n## At a glance\n\nold\n\n## Entry points\n\n- x\n\n## Notes\n\nmine\n`. Generated `# p\n\n## At a glance\n\nnew\n`. Names `("At a glance", "Entry points")`. After the call: no `## Entry points`, no `_Version`, `new` present, `## Notes\n\nmine` kept.
   - `refresh_version_line`: write `meta.json` with `write_meta(path, new_meta(tmp_path, "0.40.0"))` and `PROJECT.md` containing `- **dummyIndex version:** 0.30.0`. Returns `True`. The line now ends `0.40.0`. A second call returns `False`. Missing `PROJECT.md` returns `False`.
2. In `_refresh_sections` (`navigation_refresh.py:166-189`):
   - when the fresh preamble has no `_Version` line, remove `(?m)^_Version [^\n]+\n\n?` from the old preamble.
   - in the loop, when `name in names and name not in fresh`, add `name` to `seen` and skip the section (`continue`).
3. In `refresh_summaries`, set the overview names to `("Stack", "Top-level layout", "Repo-root files", "Documented architecture", "How to use this file")`.
4. Add:
   ```python
   _DI_VERSION_LINE = re.compile(r"(?m)^- \*\*dummyIndex version:\*\* .*$")

   def refresh_version_line(context_dir: Path) -> bool:
       """Point PROJECT.md's dummyIndex version line at meta.json's stamp; True if rewritten."""
   ```
   Read meta with `read_meta` (from `.meta`, and catch `OSError`, `ValueError`). Read `PROJECT.md` (missing: `False`). Substitute with a lambda (`count=1`). Write with `write_text_atomic` only when the text changed.
5. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_summaries.py -q`

### T3. `hooks_requirements.py`: visible upgrade failure (C7)

1. New test `tests/context/test_update_path_hook.py` (integration). Copy the `native_sh` fixture, `_run`, `_commands` and `_upgrade_command` helpers from `tests/context/test_hooks_requirements.py` (do not edit that file). Write `.context/meta.json` with `{"dummyindex_version": "0.30.0"}`. Install with `install_requirements_hooks(settings, cli_version="0.39.0")`. Fake CLI `bin/dummyindex` (write with `newline=""`, `chmod 0o755`):
   - failing: `#!/bin/sh\ncase "$2" in upgrade) echo "error: refresh boom" >&2; exit 1;; esac\nexit 0\n`. Assert return code 0, `UPGRADE_FAILED_LINE in stdout`, `"error: refresh boom" in stdout`.
   - passing: prints `dummyindex: upgraded .context/ to 0.39.0` for `upgrade`. Assert that line in stdout and `UPGRADE_FAILED_LINE not in stdout`.
2. In `hooks_requirements.py` add the constant `UPGRADE_FAILED_LINE = "dummyindex: context upgrade failed; the version stamp is held back. Run: dummyindex context upgrade"`. In `_upgrade_body` replace the line `dummyindex context upgrade --if-stale --root "$ROOT" 2>/dev/null || true` with:
   ```python
   'if ! out=$(dummyindex context upgrade --if-stale --root "$ROOT" 2>&1); then\n'
   f"  echo {shlex.quote(UPGRADE_FAILED_LINE)}\n"
   "fi\n"
   '[ -z "$out" ] || printf \'%s\\n\' "$out" | tail -n 5\n'
   ```
   Keep the grep fast path, the `requirements sync` line and the final `exit 0`.
3. Check: `.venv/Scripts/python -m pytest tests/context/test_update_path_hook.py tests/context/test_hooks_requirements.py -q`

## Wave 2 — template writer

### T4. `output/instructions.py`: `write_template_docs` + playbook ownership + linguist render (C1, C8)

1. New test `tests/context/output/test_update_path_templates.py` (unit, first line of imports: `import dummyindex.context.build  # noqa: F401  (import order: avoids a cycle)`). Cases, each on `tmp_path / ".context"`:
   - empty dir: all `PLAYBOOK_IDS` written, `HOW_TO_USE.md` written, no `features/HOW_TO_NAVIGATE.md`. The ledger has one entry per playbook with `file == template`.
   - `features/` exists: `HOW_TO_NAVIGATE.md` equals `_how_to_navigate_md()`.
   - legacy: `playbooks/add-feature.md` = `"old\n"`, no ledger: overwritten with `generate_playbook_md("add-feature")`.
   - unedited since written: run once, then set the ledger entry `template` to `"sha256:old"` and `monkeypatch.setitem(instructions._PLAYBOOK_BODIES, "add-feature", "new body\n")`: file becomes `"new body\n"`.
   - edited: run once, write `"mine\n"` into `add-feature.md`, and patch the body as above. The file stays `"mine\n"`. `needs_rewrite` has one item starting `playbooks/add-feature.md`. A second call returns no `needs_rewrite`.
   - CRLF: write the current template with `\r\n` line ends (`write_bytes`) and a matching ledger: counted as unedited (`D == T`), no `needs_rewrite`.
   - corrupt ledger (`"{"`): an existing edited playbook is kept, ledger bytes unchanged, `needs_rewrite` names `playbooks/ownership.json`.
   - `generate_how_to_use_md()` contains `` f"`{path}`" `` for each path in `linguist_generated_paths()`, contains `dummyindex context upgrade`, and does not contain `__LINGUIST_GENERATED__`.
2. In `output/instructions.py`:
   - delete `_CREATE_ONLY_PLAYBOOKS`. `write_playbook_md` always writes.
   - in `_HOW_TO_USE`, replace the hard-coded list "(`tree.json`, … `features/graph.html`)" with the token `__LINGUIST_GENERATED__`. `generate_how_to_use_md()` does a function-local `from dummyindex.context.build.upgrade import linguist_generated_paths` and replaces the token with `"(" + ", ".join(f"`{p}`" for p in paths) + ")"`.
   - in `_HOW_TO_USE`, add one bullet at the top of "## Upgrade, requirements and grounding": `- After a CLI upgrade, run \`dummyindex context upgrade\`. It refreshes the backbone and rewrites this file, \`features/HOW_TO_NAVIGATE.md\` and each unedited playbook. It keeps curated docs. It moves the version stamp last. \`rebuild --changed\` does not move a stale stamp.`

     In the layout table, split the `conventions/`, `playbooks/` row into `` `conventions/` | authored house style `` and `` `playbooks/` | generated task recipes; `playbooks/ownership.json` records which copies are unedited ``.
   - add `TemplateDocsResult` (frozen dataclass) and `write_template_docs(context_dir)` per C1. Constants: `PLAYBOOK_OWNERSHIP_REL = "playbooks/ownership.json"`. Hash helper:
     ```python
     def _doc_hash(text: str) -> str:
         from dummyindex.context.domains.equip.lifecycle.hashing import content_hash
         return content_hash(text.replace("\r\n", "\n"))
     ```
     Read disk text with `path.read_bytes().decode("utf-8")` (catch `OSError`, `UnicodeError`: treat as edited). Write the ledger with `dummyindex.context.shared.atomic_io.write_text_atomic`. Import `_how_to_navigate_md` function-locally from `dummyindex.context.domains.features.render`.
3. In `tests/context/output/test_instructions.py`, delete `test_gc_context_playbook_is_create_only` (it pins the removed create-only rule). Keep the other tests.
4. Check: `.venv/Scripts/python -m pytest tests/context/output/test_update_path_templates.py tests/context/output/test_instructions.py tests/context/output/test_template_style.py -q`

## Wave 3 — both build paths call the writer

### T5. `build/enriched_refresh.py`: templates and held baseline (C2, C4)

1. New test `tests/context/build/test_update_path_refresh.py` (integration, `_tiny_repo`):
   - legacy: overwrite `HOW_TO_USE.md`, `playbooks/add-feature.md` with `"old\n"`. Run `(root/".context/playbooks/ownership.json").unlink(missing_ok=True)`. Then `mkdir features` and write `features/HOW_TO_NAVIGATE.md` `"old\n"`. After `refresh_deterministic_artifacts(root)`: all three equal their generators, ledger exists, `"HOW_TO_USE.md" in result.written`.
   - curated bytes untouched: write `features/INDEX.json` and `features/curated/spec.md` sentinels. Their bytes are equal after refresh.
   - needs rewrite: after one refresh, write `"mine\n"` into `add-feature.md` and set its ledger `template` to `"sha256:old"`. Then `result.needs_rewrite` names it. The file is still `"mine\n"`.
   - failed graph: edit `src/main.py`. Then `monkeypatch.setattr(enriched_refresh, "build_graph", boom)` where `boom` raises `RuntimeError`. The `map/files.json` bytes equal the pre-run bytes. `result.failed` is non-empty. Assert `"map/files.json" not in result.written`.
   - older CLI: `_set_stamp(root, "9.9.9")`, write `"newer guide\n"` into `HOW_TO_USE.md`, call `refresh_deterministic_artifacts(root, dummyindex_version="0.1.0")`: `HOW_TO_USE.md` is still `"newer guide\n"`.
2. In `refresh_deterministic_artifacts`:
   - move `write_files_map(...)` and its `written.append` from line 130 to after the graph `try` block, under `if not failed:`. Comment: `# files.json is the change baseline: hold it back on failure so the next rebuild --changed retries.`
   - before the refresh writes meta, read the stored version with `read_meta` (`OSError`/`ValueError` give `None`). Then set `older_cli = dummyindex_version is not None and not allow_downgrade and compare_versions(stored, dummyindex_version) is VersionOrder.NEWER` (both already imported at `enriched_refresh.py:56`). Skip the template step below when `older_cli`. Comment: `# an older CLI must not write older guides over newer ones`.
   - after the graph block and before the files.json write, add a `try` with a function-local `from dummyindex.context.output.instructions import write_template_docs`. In it, call `templates = write_template_docs(context_dir)` and `written.extend(templates.written)`, and keep `templates.needs_rewrite`. On `Exception`: `warnings.warn(...)`, `failed.append(("HOW_TO_USE.md", repr(exc)))`.
   - return `needs_rewrite` in `RefreshResult` (new field `needs_rewrite: tuple[str, ...] = ()`, and update the docstring).
3. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_refresh.py tests/context/build/test_enriched_refresh_stamp.py -q`

### T6. `build/runner.py`: full build uses the shared writer (C2)

1. New test `tests/context/build/test_update_path_full_build.py` (integration, `_tiny_repo`): `result = build_all(root)`. `playbooks/ownership.json` has an entry for each id in `PLAYBOOK_IDS`. `"playbooks/ownership.json"` and `"HOW_TO_USE.md"` are in `result.written`. Then write `"mine\n"` into `playbooks/fix-bug.md`, set its ledger `template` to `"sha256:old"`, run `build_all(root)` again: the file is still `"mine\n"`.
2. In `_write_all` (`runner.py:388-404`) replace the `write_how_to_use_md` call and the playbook loop with `written.extend(write_template_docs(context_dir).written)`. Update the import block (`runner.py:67-71`): import `write_template_docs`. Remove `PLAYBOOK_IDS`, `write_how_to_use_md`, `write_playbook_md` if nothing else in the file uses them (`ruff` confirms).
3. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_full_build.py tests/context/build/test_runner.py tests/context/build/test_output_hygiene.py -q`

## Wave 4 — upgrade pipeline and incremental rebuild

### T7. `build/context_upgrade.py`: migrations, needs rewrite, version line (C5, C6)

1. New test `tests/context/build/test_update_path_upgrade.py` (unit). Copy `_runner` and `_project` from `tests/context/build/test_context_upgrade.py`. Pass `refresh=RefreshResult(context_dir=context_dir, written=())` so no real refresh runs.
   - in-range: `monkeypatch.setattr(context_upgrade, "CONTEXT_MIGRATIONS", (m("0.20.0"), m("0.35.0"), m("0.41.0")))`, stamp `0.30.0`, CLI `0.40.0`: only `0.35.0` ran (record calls in a list). Its note is in `report.needs_rewrite` and `"needs rewrite: <note>"` is in `report.warnings`.
   - failing migration: stamp stays `0.30.0` (`read_meta`), `STAMP_HELD_WARNING in report.warnings`, `report.errors` names `migration`.
   - refresh notes: `RefreshResult(..., needs_rewrite=("playbooks/x.md: k",))` shows in `report.needs_rewrite`.
   - version line: `PROJECT.md` with `- **dummyIndex version:** 0.30.0`. After a clean run, it ends `0.40.0`.
   - registry: `CONTEXT_MIGRATIONS` is sorted by `parse_version(m.introduced_in)` and every version parses.
   - `pending_migrations("garbage", "0.40.0", (m("0.35.0"),))` returns the migration (unknown stamp runs all).
2. In `build/context_upgrade.py`:
   - add `STAMP_HELD_WARNING` and use it at line 181.
   - add `ContextMigration`, `CONTEXT_MIGRATIONS = ()` and `pending_migrations(stored, target, registry)` per C5 (reuse `compare_versions`, `VersionOrder`).
   - `UpgradeReport.needs_rewrite: tuple[str, ...] = ()`.
   - `upgrade_project` passes `stored` to `_run`. In `_run`, collect `result.needs_rewrite` after step 1. After step 4, apply `pending_migrations(stored, package_version, CONTEXT_MIGRATIONS)` (read the module global at call time so the monkeypatch works) through `_attempt(f"migration {m.name}", lambda m=m: m.apply(context_dir), errors)`. A migration that returns sets `changed = True` and appends `f"migration:{m.name}"` to `steps`.
   - in `_run`, also add `f"needs rewrite: {note}"` to `warnings` for every note. After the stamp step, when `errors` is empty, run `_attempt("project-md", lambda: refresh_version_line(context_dir), late)` and extend `warnings` with `late`. A failure there is a warning, because the stamp already moved.
3. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_upgrade.py tests/context/build/test_context_upgrade.py -q`

### T8. `build/incremental.py`: hold a stale stamp, no quick exit when stale (C3, C4)

1. New test `tests/context/build/test_update_path_incremental.py` (integration, `_tiny_repo`, `_make_curated`, `_set_stamp`):
   - stale curated, no edit: `_set_stamp(root, "0.1.0")`. Overwrite `HOW_TO_USE.md` with `"old\n"`. `rebuild_changed(root, dummyindex_version="9.9.9")` gives `skipped is False`, `preserved_enriched is True`, `stamp_held is True`. The stamp is still `0.1.0`. `HOW_TO_USE.md` equals `generate_how_to_use_md()`.
   - current curated, no edit: `_set_stamp(root, "9.9.9")`. The result `skipped is True` (control).
   - stale deterministic (no `_make_curated`), edited `src/main.py`: `build_result is not None`, stamp still `0.1.0`, `stamp_held is True`.
   - retry after failure: curated, current stamp, edit `src/main.py`. The first call has `enriched_refresh.build_graph` patched to raise. Undo the patch. The second call gives `skipped is False`.
2. In `rebuild_changed`:
   - before the quick exit: `stale = dummyindex_version is not None and is_stale(context_dir, dummyindex_version)` (function-local import from `dummyindex.context.build.context_upgrade`). Read the stored version with `read_meta` in a `try` (`OSError`, `ValueError`: `None`).
   - quick exit only when `not stale`.
   - curated path: pass `advance_stamp=not stale`.
   - full-build path: after `build_all`, when `stale` and the stored version is set, call `advance_version_stamp(context_dir, stored, allow_downgrade=True)`. Add it to the existing `from dummyindex.context.build.enriched_refresh import (...)` block at `incremental.py:17-20`. Comment: `# build_all stamps the CLI version; put the stale stamp back so only context upgrade moves it.`
   - `IncrementalResult.stamp_held: bool = False`. Set it to `stale` on both paths. Update the docstrings (`rebuild_changed`, module).
3. In `tests/context/build/test_incremental.py`, rename `test_enriched_changed_rebuild_advances_dummyindex_version` to `test_enriched_changed_rebuild_holds_stale_stamp`. Assert the stamp stays `"0.15.0"`, `result.stamp_held is True`, and the anchor stays `"anchorsha0"`. Fix its docstring.
4. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_incremental.py tests/context/build/test_incremental.py tests/context/build/test_index_repair.py tests/context/test_drift.py tests/context/domains/test_source_docs.py -q` (the last three also call `rebuild_changed`). `tests/context/cli/test_cli.py:90` and `tests/context/cli/test_rebuild_migration.py:69-75` still skip. The reason: `init` stamps `PACKAGE_VERSION` (`installer/common.py:18`). That is the same `importlib.metadata` version that `cli/rebuild.py` passes, so the stamp is not stale.

## Wave 5 — CLI and skill text

### T9. `cli/rebuild.py`: print the held stamp and needs-rewrite notes (C3)

1. New test `tests/context/cli/test_update_path_rebuild_cli.py` (integration): `_tiny_repo`, `_make_curated`, `_set_stamp(root, "0.0.1")`. `dispatch(["rebuild", "--changed", str(root)])` (from `dummyindex.context.cli`) returns 0. `capsys` stdout contains `version stamp held back` and `` `dummyindex context upgrade` ``. Second case: current stamp (`_set_stamp(root, importlib.metadata.version("dummyindex"))`), an edited `add-feature.md` with ledger `template` `"sha256:old"`, and an edit to `src/main.py`: stdout contains `needs rewrite: playbooks/add-feature.md`.
2. In `cli/rebuild.py`:
   - in `_print_enriched_summary`, after `_print_migration`, print `f"  needs rewrite: {note}"` for each `refresh.needs_rewrite`.
   - add `_print_stamp_held(result, di_version)`: when `result.stamp_held`, print `f"  version stamp held back: .context/ is older than CLI {di_version}; run \`dummyindex context upgrade\` to finish the upgrade."`. Call it on the enriched and the full-build branches of `--changed`.
3. Check: `.venv/Scripts/python -m pytest tests/context/cli/test_update_path_rebuild_cli.py tests/context/cli/test_cli.py tests/context/cli/test_rebuild_migration.py -q`

### T10. `dummyindex/skills/update/SKILL.md`: right strings, right fix (C7)

1. New test `tests/context/build/test_update_path_skill_text.py` (unit): read `REPO_ROOT / "dummyindex/skills/update/SKILL.md"` (`from tests.paths import REPO_ROOT`). Assert it contains `"version stamp not advanced"`, `STAMP_HELD_WARNING.split(":")[0]` (that is `version stamp held back`), `"dummyindex context upgrade"` and `"needs rewrite:"`. Also assert `"version stamp not advanced" in format_migration_report(LayoutMigration(), (("a", "e"),))[0]` so the skill and the CLI stay in step.
2. Replace the two paragraphs at `SKILL.md:132-134` ("A stamp that did not advance…" through "…as moved.") with ASD-STE100 text:

   ```markdown
   **A stamp that did not advance is a named failure.** Look in step 3's output for `version stamp not advanced` or `version stamp held back`. Each line means that a step failed. The repo stamp kept its old version on purpose.

   Show the artifact or step and the error from that line. Fix the cause. Then run `dummyindex context upgrade`. It runs every step again and moves the stamp last. Do not run step 3 again in a loop. Do not report the repo layer as moved.

   A `needs rewrite:` line names a doc that the upgrade did not overwrite, because a person or restyle edited it. Merge the newer template into it by hand. Or delete the file: the next `dummyindex context upgrade` writes the template.
   ```
3. Check: `.venv/Scripts/python -m pytest tests/context/build/test_update_path_skill_text.py tests/test_skills_doc_hygiene.py -q` (the hygiene file belongs to lane A, so run it and do not edit it. Report a failure that your text causes and fix your text).

## Wave 6 — acceptance

### T11. Lane C sweep

1. `.venv/Scripts/python -m pytest tests/context/build/test_update_path_gitattributes.py tests/context/build/test_update_path_summaries.py tests/context/test_update_path_hook.py tests/context/output/test_update_path_templates.py tests/context/build/test_update_path_refresh.py tests/context/build/test_update_path_full_build.py tests/context/build/test_update_path_upgrade.py tests/context/build/test_update_path_incremental.py tests/context/cli/test_update_path_rebuild_cli.py tests/context/build/test_update_path_skill_text.py -q`
2. `.venv/Scripts/python -m pytest tests/context/build tests/context/output tests/context/cli/test_cli.py tests/context/cli/test_rebuild_migration.py tests/context/cli/test_init_cli.py tests/context/test_hooks_requirements.py tests/context/test_drift.py tests/context/domains/test_source_docs.py tests/test_install.py -q > D:/temp/ctxfix/c-sweep.log 2>&1`. Compare failures with `D:/temp/ctxfix/baseline-failures.txt`. Fix new failures in lane C files. List failures in other lanes' files in the report.
3. `.venv/Scripts/python -m ruff check dummyindex/context/build/upgrade.py dummyindex/context/build/navigation_refresh.py dummyindex/context/hooks_requirements.py dummyindex/context/output/instructions.py dummyindex/context/build/enriched_refresh.py dummyindex/context/build/runner.py dummyindex/context/build/context_upgrade.py dummyindex/context/build/incremental.py dummyindex/context/cli/rebuild.py`

## Reused symbols

- `content_hash` — `domains/equip/lifecycle/hashing.py` (ownership hashes, with the same pristine-vs-edited rule as equip).
- `write_text_atomic` — `shared/atomic_io.py` (ledger, version line).
- `_attempt` — `build/upgrade.py` (contained migration and version-line steps).
- `is_stale`, `upgrade_project`, `_run`, `UpgradeReport` — `build/context_upgrade.py`.
- `refresh_deterministic_artifacts`, `RefreshResult`, `advance_version_stamp` — `build/enriched_refresh.py` (`advance_version_stamp(..., allow_downgrade=True)` also puts a held stamp back after a full build).
- `compare_versions`, `VersionOrder`, `parse_version` — `versioning.py`.
- `read_meta`, `write_meta`, `new_meta` — `build/meta.py` (used, not changed: no W0 dependency).
- `_how_to_navigate_md` — `domains/features/render.py` (used, not changed).
- `generate_how_to_use_md`, `generate_playbook_md`, `PLAYBOOK_IDS`, `_atomic_write` — `output/instructions.py`.
- `_MANAGED_GITATTRIBUTES_RULES`, `format_migration_report` — `build/upgrade.py`.

## Left out on purpose

- `build/meta.py`: no change. The ledger lives in `playbooks/ownership.json` and migrations key off the stamp, so lane C does not wait for W0.
- `domains/features/builder.py:307`: keeps its own `HOW_TO_NAVIGATE.md` write. It uses the same generator, so there is one source of text.
- `cli/upgrade.py` and `installer/install/project_init.py`: no change. They already print `warnings`, which now carry the `needs rewrite:` lines.
- The hook's baked-version grep fast path (`hooks_requirements.py:91`): kept. `test_upgrade_with_equal_stamp_does_not_spawn` pins it.
