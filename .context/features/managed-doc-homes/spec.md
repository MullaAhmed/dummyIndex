# Feature: Managed doc homes

Keeps internal planning docs (plans, specs, design docs, audits) in managed `.context/` homes, not `docs/`. One location-gated classifier backs relocation and the stray guard. A citation guard blocks durable docs from linking disposable workspaces.

## Architecture

`dummyindex/context/domains/docguard/classify.py:40` `classify_doc_path` is the single stray verdict. Consumers:

1. **Migration** (`domains/docguard/migrate.py`, `cli/migrate_docs.py`) relocates strays into managed homes.
2. **Stray guard** (`domains/docguard/decision.py:20`, `cli/guard_doc_write.py`) denies a fresh `Write` that creates a stray.
3. **Citation guard** (`domains/docguard/citations.py`, `cli/guard_doc_write.py:188`) denies new workspace citations in durable docs.

`check --refs` (`cli/check.py:335`) and closeout (`domains/proposals/closeout.py:343,400`) reuse the predicate.

## Citation guard

- Tools: `Write`, `Edit`, `MultiEdit` (`guard_doc_write.py:35`).
- Pattern: `proposals` or `audits`, separator, slug, separator. Slash or backslash (`citations.py:12`).
- Durable set: feature `spec.md`, `plan.md`, `concerns.md`, `PROJECT.md`, `architecture/overview.md`, `conventions/*.md` except `naming.md`. Not `council/` (`citations.py:35-57`).
- Only added citations deny (set difference against disk, `citations.py:30-32`).
- `Write` scans `content` (`_new_texts`, `guard_doc_write.py:138-151`).
- `Edit` and `MultiEdit` scan the post-edit text, with each edit applied in order (`_post_edit_text`, `guard_doc_write.py:169-185`, call `:205`).
- `doc_guard_allow` never exempts citations (`guard_doc_write.py:97`).
- The deny asks agents to state facts (`guard_doc_write.py:208-218`).
- Input over 1 MB is unscanned (`guard_doc_write.py:37,199`).

## Key components

- `context/git.py:20-84`: `is_git_repo`, `run_git`, `is_tracked`.
- `classify.py:105` `group_strays`: pure, lexical. Docs gate `classify.py:73-75`. Planning segments `constants.py:44`. Excluded `docs/{guide,reference,sources}` (`constants.py:52`).
- `migrate.py:40` `enumerate_strays`, `:67` `plan_moves`, `:136` `apply_moves` (dry-run unless `yes`).
- `decision.py:20` `decide` returns `deny` only for a placeable stray.
- `guard_doc_write.py:40-50` `run`: fail-open, never `exit 2`.
- `domains/proposals/store.py` `write_proposal_json` writes `proposal.json` at `done`.

## Config and wiring

- `read_doc_guard_settings` (`domains/config.py:577`) tolerantly reads `doc_guard_enabled`, `doc_guard_allow`. Defaults `(True, ())`.
- `doc_guard_enabled` gates the citation and stray checks (`guard_doc_write.py:70-74`).
- `context/hooks.py:246-265`: PreToolUse matcher `Write|Edit|MultiEdit|Agent|Task|SendMessage` (`hooks.py:248`), built from `_SILENT_GATE`.
- Verbs: `dummyindex/context/enums.py:158` (`GUARD_DOC_WRITE`), `check --refs` (`cli/check.py:62-63,90-91`).

## Language hint

- `LANGUAGE_TOOLS` (`Agent`, `Task`, `SendMessage`) runs first in `_decide` (`guard_doc_write.py:58-59`). `doc_guard_enabled` does not gate it.
- `Agent`/`Task` read `prompt`; `SendMessage` reads `message`. Non-string or oversize input is silent (`_language_hint`, `:107-135`).
- `cjk_share` (`domains/docguard/language.py`) strips fenced code, inline code, URLs, paths, and filenames. After stripping, under 200 non-whitespace characters return `None`.
- Otherwise it returns CJK / (CJK + Latin words). CJK is U+4E00–U+9FFF and U+3400–U+4DBF.
- `needs_warning` is true below 0.5.
- Output: one `hookSpecificOutput.additionalContext` line, no `permissionDecision`.
- The text asks for concise Chinese prompts. Code, commits, docs, and reports stay English.

## Invariants

- A deny affects one tool call, with a reason. Never `exit 2`.
- Unplaceable strays fail open (`decision.py:29-35`). Citation errors fail open (`guard_doc_write.py:81-84`).
- The stray guard is `Write`-only (`guard_doc_write.py:89-92`).
- The guard reads and decides only. Hooks never rebuild the backbone.
- Migration never clobbers a non-empty file (`migrate.py:306-313`).
- Language hints only warn, never deny.
- When enabled, the stray guard denies `writing-plans` output under `docs/superpowers/{plans,specs}`. `plans` and `specs` are not excluded (`constants.py:44`, `:52`).
- `doc_guard_allow` exempts those paths (`guard_doc_write.py:97`).
