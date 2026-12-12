# Agent-facing instructions — plan

confidence: INFERRED

## Bounded context

One module, `dummyindex/context/output/instructions.py` (827 lines), emits the Claude-facing documents. They make a `.context/` index self-navigable without the CLI: `HOW_TO_USE.md`, `architecture/overview.md` and `playbooks/*.md`. Every `generate_*` function is pure: string in, string out. Side effects live in the three `write_*` wrappers and in `write_template_docs`. The feature owns one store, the playbook ledger `playbooks/ownership.json`.

Four test files guard the contracts. `tests/context/output/test_instructions.py` covers behavior and `build_all`. `test_update_path_*.py` cover the template-doc rewrite and the ledger. `test_instructions_import.py` guards the import cycle. `tests/test_skills_doc_hygiene.py` locks the hand-authored prose with string tests.

## Upstream and downstream

- **Upstream:** `DocCatalog` and `DocEntry` (`context.domains.source_docs`) and `DOC_CONFIDENCE_ORDER` (`context.enums`). `FilesMap`, `SymbolsMap` and `Meta` load only under `TYPE_CHECKING` (`instructions.py:20-24`). `write_text_atomic` from `shared.atomic_io` loads at module level (`:20`). Function-local imports reach `build.upgrade`, `domains.features.render` and `domains.equip.lifecycle.hashing`. They avoid cycles.
- **Downstream:** `build.runner.build_all` writes the overview. It calls `write_template_docs` unless the CLI is older than the stamp (`dummyindex/context/build/runner.py:211`, `:423-424`). `build.enriched_refresh` calls it on each refresh unless the CLI is older than the stamp (`dummyindex/context/build/enriched_refresh.py:194-195`). `build.navigation_refresh` regenerates the overview (`dummyindex/context/build/navigation_refresh.py:213-214`).
- **Cycles:** none at run time. The module sits below `build` and above `domains`.

## Patterns named

- **Template-as-constant.** `_HOW_TO_USE` (`instructions.py:29-184`) and `_PLAYBOOK_BODIES` (`:414-625`) are frozen, hand-authored strings. One placeholder in `_HOW_TO_USE` is filled at call time (`:187-192`).
- **Pure generator plus boundary writer.** Each `write_*` (`:642`, `:646`, `:663`) passes a string to `write_text_atomic`. The shared helper writes a unique temp sibling and retries a Windows `PermissionError` (`dummyindex/context/shared/atomic_io.py:87-117`).
- **Dict-keyed dispatch.** `generate_playbook_md` (`:631-636`) indexes `_PLAYBOOK_BODIES` and raises `KeyError` on a miss. `_role_hint_for` (`:376-377`) returns `None` on a miss.
- **Signal-substring filter.** `_select_architecture_docs` (`:392-408`) keeps docs whose filename matches `_ARCH_DOC_SIGNALS` (`:382-389`) or whose title says "architecture". It sorts by `DOC_CONFIDENCE_ORDER`.
- **Ownership ledger.** `write_template_docs` (`:716-827`) hashes each playbook after writing it. A later run rewrites only a playbook that still matches its record. `_doc_hash` normalizes CRLF so a Windows checkout counts as unedited (`:685-689`).
- **Frozen per-row summary.** `_DirSummary` (`:251-256`) holds one record per top-level dir. `_group_files_by_top_level_dir` and `_group_symbols_by_top_level_dir` (`:356-373`) build it.

## Data model

State is four in-module literals: `_HOW_TO_USE`, `_DIR_ROLE_HINTS` (`:198-247`), `_ARCH_DOC_SIGNALS` and `_PLAYBOOK_BODIES`. The ledger maps a playbook id to `{file, template}` hashes, plus `edited: true` for a kept playbook (`:699-713`). `_PROTECTED_PLAYBOOKS` holds `gc-context` (`:669`).

## Decisions

- **Templates over generation.** `HOW_TO_USE.md` and the six playbooks hold process prose. They are constants locked by string tests, not text assembled from the index.
- **A person's edit beats the template.** The ledger lets an upgrade refresh unedited docs and keep edited ones. The result reports a changed template once, as `needs_rewrite`.
- **Unknown ownership keeps the file.** An unreadable ledger or a malformed entry keeps the playbook. Only a legacy repo with no ledger replaces a differing playbook, and it says so in `replaced`.
- **Navigation docs are pure templates.** `HOW_TO_USE.md` and `features/HOW_TO_NAVIGATE.md` have no ownership record (`:719-721`). Each run replaces them. The feature builder also rewrites `HOW_TO_NAVIGATE.md` on every build, so a record would not protect it.
- **AST-derived is truth.** `architecture/overview.md` comes from maps and meta. Catalog docs are advisory.
- **Stable ids key navigation.** `feature_id` keys the navigation table. `PLAYBOOK_IDS` is sorted, so emission order is deterministic (`:628`).

## Open questions

- **No playbook extension seam.** The set is fixed at six. A new kind means editing `_PLAYBOOK_BODIES`.
- **`repo_root` is unused.** `generate_architecture_overview_md` takes `repo_root` (`instructions.py:260`) and never reads it. The overview comes from the maps.
