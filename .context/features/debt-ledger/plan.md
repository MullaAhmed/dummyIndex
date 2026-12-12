# Technical-debt ledger — plan

confidence: INFERRED

## Bounded context

The feature has one domain (`dummyindex/context/domains/debt/`) and one wire-only CLI boundary (`dummyindex/context/cli/debt.py`). The domain owns a **pure, read-only harvest** of Python debt markers into a frozen `DebtLedger`. The CLI owns all I/O: argument parsing, rendering, and the one write path (`--write`). Nothing here changes source, calls an LLM, or persists outside the explicit `--write` gate.

- **Domain.** `harvest.py` is the harvester. `models.py` holds the frozen `DebtRow` and `DebtLedger`. `dummyindex/context/domains/debt/__init__.py` re-exports `harvest_debt` and the two models.
- **CLI boundary.** `dummyindex/context/cli/debt.py` has `run` (`dummyindex/context/cli/debt.py:21-59`), the renderers (`dummyindex/context/cli/debt.py:62-106`), and `_persist` (`dummyindex/context/cli/debt.py:109-120`).
- **Wiring.** `ContextSubcommand.DEBT = "debt"` (`dummyindex/context/enums.py:155`). The dispatch table imports the module and maps it (`dummyindex/context/cli/__init__.py:25,141`). The help text is in `dummyindex/context/cli/help.py:301-309`.
- **Tests.** `tests/context/domains/debt/test_harvest.py` and `tests/context/cli/test_debt_cli.py`.

## Patterns named

- **Deterministic harvester.** `harvest_debt` runs `detect()`, keeps the `.py` files under the scan root, reads the comment tokens of each file, and sorts rows by `(rel_path, line)` before it freezes the ledger (`dummyindex/context/domains/debt/harvest.py:26-56`). Pure tokenizing and a stable sort make a rerun on an unchanged tree byte-identical.
- **True-comment-token guard.** A marker counts only for a comment token that starts its own line and starts with a prefix (`dummyindex/context/domains/debt/harvest.py:74-81,86-96`). A `# TODO:` token inside a string literal never matches.
- **Structured-marker parse.** `_parse_marker` splits `# DEBT: <ceiling>; upgrade: <trigger>` on the first `_UPGRADE_SEP` (`dummyindex/context/domains/debt/harvest.py:23,99-138`). An empty `upgrade:` clause becomes a no-trigger row and does not raise (`dummyindex/context/domains/debt/harvest.py:123-124`).
- **Shared prefix, one source.** `DEBT_PREFIXES` is imported from `dummyindex/context/pipeline/extract/python_rationale.py:19` and not copied (`dummyindex/context/domains/debt/harvest.py:16`). Rationale extraction uses the same tuple (`dummyindex/context/pipeline/extract/python_rationale.py:23`).
- **Frozen dataclass with `to_dict()`.** `DebtRow` and `DebtLedger` follow the project convention (`.context/conventions/coding-practices.md`). Each has a hand-written `to_dict()` with a stable key order (`dummyindex/context/domains/debt/models.py:31-39,56-61`).
- **Wire-only CLI.** The CLI parses argv, imports the domain lazily, renders, and exits (`dummyindex/context/cli/debt.py:21-59`). The domain never imports `cli`. The subcommand name sits on the `ContextSubcommand` enum.

## Dependencies surfaced

- **Rationale prefixes.** `DEBT_PREFIXES` is the load-bearing port seam. The feature is the ledger view over the prefix set that ingest already extracts.
- **`drift._rel_or_none`** (`dummyindex/context/drift.py:529-534`) makes each path repo-relative POSIX, so no row leaks a home directory (`dummyindex/context/domains/debt/harvest.py:44-46`).
- **`detect()`** (`dummyindex/context/pipeline/io/detect.py:457`) supplies the file list. It excludes linked paths by default (`dummyindex/context/pipeline/io/detect.py:527-536`).
- **Drift signal (`community-8`).** Drift answers what changed. The ledger answers what was deferred. They are siblings, and the harvester reads no drift state.

## Decisions promoted

- **Python only (v1).** The harvester scans `.py` files only, because the markers use `#` comment syntax (`dummyindex/context/domains/debt/harvest.py:40-42`). It inherits the ignore and sensitive-file rules of `detect()`. A TS or JS `// TODO:` is out of scope.
- **No-trigger is the rot-risk class.** Three cases give `no_trigger=True` with no error: a plain marker, a `# DEBT:` with an absent or empty `upgrade:` clause, and a malformed marker (`dummyindex/context/domains/debt/harvest.py:110-138`). The tally `M` equals `no_trigger_count` (`dummyindex/context/cli/debt.py:83-84`).
- **Deterministic, no LLM, no implicit write.** The harvester writes nothing. Only an explicit `--write` persists, and the file is always the markdown view (`dummyindex/context/cli/debt.py:52-56`).
- **Reuse, not copy.** `DEBT_PREFIXES` and `_rel_or_none` each have one change point.
- **Soft harvest, loud write.** The harvester skips an unreadable file in silence (`dummyindex/context/domains/debt/harvest.py:47-52`). A `--write` that fails raises to the user, because `_persist` does not catch the error (`dummyindex/context/cli/debt.py:109-120`).

## Open questions

- Do TS and JS `// TODO:` markers need a second prefix set, or do they stay out?
- Only line-leading comments match (`dummyindex/context/domains/debt/harvest.py:75-77`). Should `x = 1  # TODO: ...` count?
- Should `--write` output feed the drift signal? A stale `.context/debt.md` could then be flagged.
