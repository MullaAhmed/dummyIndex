## Data integrity

- **Fixed temp name in `_atomic_write`.** It writes `<file>.tmp`, then calls `replace()` (`dummyindex/context/output/instructions.py:821-825`). The canonical helper uses a unique temp sibling, because hooks from two profiles can write one repo at once (`dummyindex/context/shared/atomic_io.py:87-117`). The SessionStart hook runs `context upgrade --if-stale`, and the refresh calls `write_template_docs` (`instructions.py:726`). Two overlapping writers can share one temp name and clobber each other. The helper also retries a Windows `PermissionError`. This copy does not. Fix path: route the `write_*` wrappers and `write_template_docs` through `write_text_atomic`, which the ledger write already uses (`:814`). Medium severity.
- **`HOW_TO_USE.md` has no ownership check.** `write_template_docs` overwrites it and `features/HOW_TO_NAVIGATE.md` on every run (`:726-732`). A hand edit is lost with no report. Playbooks get a ledger, but these two do not. Intended today, since the template says it rewrites them. Low severity.
- **A malformed ledger entry stays malformed.** The entry keeps its playbook and adds `needs_rewrite` text on every run (`:793`, `:798`, `:817`). The feature never repairs the ledger itself. The note tells the user to repair or delete the file. Low severity.
- **Regeneration is deterministic.** The `generate_*` functions read no disk, clock or randomness. `PLAYBOOK_IDS` is sorted (`:622`). `_select_architecture_docs` sorts by `DOC_CONFIDENCE_ORDER` (`:405`). A rerun over an unchanged index gives identical files.
- **`KeyError` on a miss is the right failure.** `generate_playbook_md` lists the valid ids and writes nothing (`:625-630`).

## Security

Index-derived strings flow unsanitized into `architecture/overview.md`. Agents read that doc as navigation. The output is not rendered in a browser, so the risk is markdown or prompt injection into an agent-facing doc.

- **HIGH: source-doc title rendered verbatim.** The title comes from the H1 of a catalogued doc and goes into the list line unescaped (`instructions.py:336-338`). A `docs/architecture.md` with an instruction-shaped H1 is selected by the filename signal (`:380-387`, `:396-397`). It then sorts to the top of "Documented architecture" (`:405`). Fix: strip control and markdown tokens, join to one line and cap the length.
- **HIGH: link injection through `d.path`.** `d.path` is both link text and href (`:338`). A legal `)` or `](` in a filename forges a link target. Fix: percent-encode the href and escape the text.
- **MEDIUM: dir and file names are unescaped in table cells and lists.** A backtick, pipe or newline in a name breaks the row (`:306-309`, `:319`). Fix: escape backticks and pipes. Reject newlines.
- **LOW: no bound on catalog or layout size.** The loops emit one line per match (`:313-340`). A flood of docs buries the AST ground truth. Fix: cap and elide.
- **NOTE: the atomic write is not a trust control.** `_atomic_write` only prevents torn reads. The ledger holds content hashes, not secrets. The detect-secrets text in the template is advice, and this feature does not enforce it (`:161-172`).

## Product surface

- **The main package renders as `_unknown_`.** `_DIR_ROLE_HINTS` (`instructions.py:196-245`) has no entry for the repo's own package name. `_role_hint_for` returns `None` (`:374-375`), so `dummyindex/` reads as blank in the committed overview. Not a bug. The flagship dir has no role hint.
- **`add-feature.md` points to an `update` playbook that does not exist.** It says to treat a near-match as an update and "see `update.md` if present" (`:419`). `PLAYBOOK_IDS` has six ids, none named `update` (`:622`). The "if present" guard avoids a broken link. The agent still has nowhere to go.
- **Playbooks are stack-generic.** `add-endpoint` and `add-migration` assume an HTTP router and a migration tool (`:447-516`). A Python CLI repo needs neither. Its real recurring tasks have no recipe, such as adding a `context <verb>` subcommand. There is no extension seam.
- **The overview has no language threshold.** `meta.languages` lists every language with equal weight. A stray hook script reads like a peer of the main stack.
- **The overview freshness rule is unstated.** `rebuild --changed` refreshes its mechanical sections (`dummyindex/context/build/navigation_refresh.py:205-226`). The two-layers rule never names `architecture/overview.md` (`instructions.py:176-182`). The agent cannot learn that from the template.
- **Playbook edits are silent until the template changes.** A kept playbook produces a `needs_rewrite` note only when its template hash moves (`:756-764`). A user who edited a playbook gets no signal on later runs. Intended, but the note appears once.
