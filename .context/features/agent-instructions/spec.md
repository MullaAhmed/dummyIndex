# Agent-facing instructions — spec

confidence: INFERRED

## Intent

Emit the Claude-facing documents that make `.context/` self-navigable without the CLI. They are `HOW_TO_USE.md`, `architecture/overview.md` and `playbooks/*.md`. The generators return strings and read no disk. Only `write_template_docs` reads the playbook ownership ledger. Output is diff-stable (`dummyindex/context/output/instructions.py:1-8`).

## User-visible behavior

**`HOW_TO_USE.md`** is a hand-authored template (`instructions.py:29-184`). `generate_how_to_use_md` fills one placeholder with the managed `linguist-generated` paths from `build/upgrade.py` (`:187-192`). The template tells the agent to read `.context/` before grepping:
- Two layers. The deterministic backbone refreshes with `rebuild --changed`. The curated layer updates through read-only `reconcile`, then `/dummyindex --recouncil`, then `reconcile-stamp --feature <id>` for each feature, then a bare `reconcile-stamp` (`:81-93`).
- A navigation table keyed on `feature_id`, and a "walk the tree, do not grep" procedure. `dummyindex context query` is an optional first cut, capped at 16,000 bytes (`:36-69`).
- The code wins. The user's explicit instruction overrides a spec or plan (`:93`).
- Commit policy. Commit all of `.context/` except `cache/` and `_doc_backups/`. The table adds `features/<id>/basis.json`, `drift-acks.json`, `playbooks/ownership.json`, the GC anchor and fleet runs. It marks `gc/evolution.jsonl` and `gc/evolve/` as inert, deletable history (`:101-122`, `tests/context/output/test_instructions.py:98-101`).
- The GC lifecycle. `gc delete --auto` removes a committed, clean doc or council folder unprompted. Other deletions need confirmation (`:124-152`).
- An upgrade section. `context upgrade` rewrites this file and each unedited playbook. `.context/config.toml` declares the required setup (`:154-161`).
- A secret-scanner note. Scope the detect-secrets exclusion to `map/` and `source-docs/INDEX.json` (`:163-174`).

**`architecture/overview.md`** is derived from the file and symbol maps plus meta (`:259-353`). It holds a Stack block and a layout table. Each row has a role hint, file count, symbol count and languages (`:298-312`). It lists root files (`:315-321`). With a `DocCatalog`, it adds a "Documented architecture" section. That section is labelled **advisory only** and sorts high-confidence first (`:323-343`, `:392-408`). Role hints come from a fixed lookup (`:198-247`, `:376-377`).

**`playbooks/*.md`** are six static recipes in `_PLAYBOOK_BODIES` (`:414-625`): `add-endpoint`, `add-feature`, `add-migration`, `fix-bug`, `gc-context` and `refactor`. `gc-context` forbids a council delete while that council runs (`:610-611`). `generate_playbook_md` raises `KeyError`, listing the valid ids, for an unknown id (`:631-636`).

**Template docs.** `write_template_docs(context_dir)` writes `HOW_TO_USE.md`, `features/HOW_TO_NAVIGATE.md` and every playbook (`:716-827`). The first two have no ownership record, so each run replaces them (`:719-721`). The ledger `playbooks/ownership.json` records the hash of each playbook it wrote. The rules are:
- A playbook with no record, or one that equals the template, is written.
- A playbook that differs from its recorded hash is edited. It stays. If the template changed, the result lists it in `needs_rewrite` once.
- An unreadable ledger keeps every existing playbook. A malformed entry keeps its own playbook (`test_update_path_ledger_fixes.py:31-40`).
- On a legacy first run with no ledger, a differing playbook is replaced and reported in `replaced`.
- `gc-context` was hand-authored in the base release. With no record it stays and is recorded as edited (`:669`, `test_update_path_gc_context.py:25-77`).

## Contracts

Public names:
- `generate_how_to_use_md() -> str` (`:187-192`).
- `generate_architecture_overview_md(repo_root, files_map, symbols_map, meta, *, doc_catalog=None) -> str` (`:259-353`).
- `generate_playbook_md(playbook_id: str) -> str` raises `KeyError` for an unknown id (`:631-636`).
- `PLAYBOOK_IDS: tuple[str, ...]` is the sorted keys of `_PLAYBOOK_BODIES` (`:628`).
- `write_how_to_use_md`, `write_architecture_overview_md` and `write_playbook_md` call `write_text_atomic` (`:20`, `:642-664`). It writes a unique temp sibling (`tests/context/output/test_instructions.py:140-155`).
- `write_template_docs(context_dir) -> TemplateDocsResult` with `written`, `needs_rewrite` and `replaced` tuples of paths relative to `.context/` (`:673-682`, `:716-827`).
- `PLAYBOOK_OWNERSHIP_REL = "playbooks/ownership.json"` (`:667`).

The module imports `FilesMap`, `SymbolsMap` and `Meta` only under `TYPE_CHECKING`, to avoid an import cycle with `build` (`:20-24`). `tests/context/output/test_instructions_import.py` imports it in a fresh process.

## Examples

- `generate_playbook_md("add-feature")` starts with `# Playbook — add a feature` and cites `map/symbols.json` (`test_instructions.py:319-323`).
- The overview for `src/`, `tests/` and `README.md` shows the layout table and root file. A flat repo yields "No subdirectories detected" (`test_instructions.py:162-220`).
- An edited playbook is kept and reported once. A CRLF copy of the template counts as unedited (`test_update_path_templates.py:116-143`).
- Doc-hygiene tests reject the `install --scope user` remedy and a bare `dummyindex --recouncil` verb. They pin the read-only `reconcile` wording and the `feature_id` contract (`tests/test_skills_doc_hygiene.py:122-194`, `:629-668`).
