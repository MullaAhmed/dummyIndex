# Technical-debt ledger — plan

confidence: INFERRED

## Bounded context

The feature has one domain (`dummyindex/context/domains/debt/`) and one wire-only CLI boundary (`dummyindex/context/cli/debt.py`). The domain owns a **pure, read-only harvest** of Python debt markers into a frozen `DebtLedger`. The CLI owns all I/O: argument parsing, rendering, and the one write path (`--write`). Nothing here changes source, calls an LLM, or persists outside the explicit `--write` gate.

- **Domain.** `harvest.py` is the harvester. `models.py` holds the frozen `DebtRow` and `DebtLedger`. `dummyindex/context/domains/debt/__init__.py` re-exports `harvest_debt` and the two models.
- **CLI boundary.** `dummyindex/context/cli/debt.py` has `run` (`dummyindex/context/cli/debt.py:21-55`), the renderers (`dummyindex/context/cli/debt.py:58-102`), and `_persist` (`dummyindex/context/cli/debt.py:105-116`).
- **Wiring.** `ContextSubcommand.DEBT = "debt"` (`dummyindex/context/enums.py:155`). The dispatch table imports the module and maps it (`dummyindex/context/cli/__init__.py:27,167`). The help text is in `dummyindex/context/cli/help.py:300-308`.
- **Tests.** `tests/context/domains/debt/test_harvest.py` and `tests/context/cli/test_debt_cli.py`.

## Patterns named

- **Deterministic harvester.** `harvest_debt` runs `detect()`, keeps `.py` files, scans each line, and sorts rows by `(rel_path, line)` before it freezes the ledger (`dummyindex/context/domains/debt/harvest.py:24-47`). Pure string parsing and a stable sort make a rerun on an unchanged tree byte-identical.
- **True-comment-line guard.** A marker counts only when the stripped line starts with a prefix (`dummyindex/context/domains/debt/harvest.py:62-72`). A `# TODO:` token in the middle of a line never matches.
- **Structured-marker parse.** `_parse_marker` splits `# DEBT: <ceiling>; upgrade: <trigger>` on the first `_UPGRADE_SEP` (`dummyindex/context/domains/debt/harvest.py:21,75-103`). An empty `upgrade:` clause becomes a no-trigger row and does not raise (`dummyindex/context/domains/debt/harvest.py:99-100`).
- **Shared prefix, one source.** `DEBT_PREFIXES` is imported from `dummyindex/context/pipeline/extract/python_rationale.py:19` and not copied (`dummyindex/context/domains/debt/harvest.py:14`). Rationale extraction uses the same tuple (`dummyindex/context/pipeline/extract/python_rationale.py:23`).
- **Frozen dataclass with `to_dict()`.** `DebtRow` and `DebtLedger` follow the project convention (`.context/conventions/coding-practices.md`). Each has a hand-written `to_dict()` with a stable key order (`dummyindex/context/domains/debt/models.py:31-39,56-61`).
- **Wire-only CLI.** The CLI parses argv, imports the domain lazily, renders, and exits (`dummyindex/context/cli/debt.py:21-55`). The domain never imports `cli`. The subcommand name sits on the `ContextSubcommand` enum.

## Dependencies surfaced

- **Rationale prefixes.** `DEBT_PREFIXES` is the load-bearing port seam. The feature is the ledger view over the prefix set that ingest already extracts.
- **`drift._rel_or_none`** (`dummyindex/context/drift.py:529-534`) makes each path repo-relative POSIX, so no row leaks a home directory (`dummyindex/context/domains/debt/harvest.py:35-37`).
- **`detect()`** (`dummyindex/context/pipeline/io/detect.py:457`) supplies the file list. It excludes linked paths by default (`dummyindex/context/pipeline/io/detect.py:527-536`).
- **Drift signal (`community-8`).** Drift answers what changed. The ledger answers what was deferred. They are siblings, and the harvester reads no drift state.

## Decisions promoted

- **Python only (v1).** The harvester scans `.py` files only, because the markers use `#` comment syntax (`dummyindex/context/domains/debt/harvest.py:31-33`). It inherits the ignore and sensitive-file rules of `detect()`. A TS or JS `// TODO:` is out of scope.
- **No-trigger is the rot-risk class.** Three cases give `no_trigger=True` with no error: a plain marker, a `# DEBT:` with an absent or empty `upgrade:` clause, and a malformed marker (`dummyindex/context/domains/debt/harvest.py:86-103`). The tally `M` equals `no_trigger_count` (`dummyindex/context/cli/debt.py:79-80`).
- **Deterministic, no LLM, no implicit write.** The harvester writes nothing. Only an explicit `--write` persists, and the file is always the markdown view (`dummyindex/context/cli/debt.py:48-52`).
- **Reuse, not copy.** `DEBT_PREFIXES` and `_rel_or_none` each have one change point.
- **Soft harvest, loud write.** The harvester skips an unreadable file in silence (`dummyindex/context/domains/debt/harvest.py:38-43`). A `--write` that fails raises to the user, because `_persist` does not catch the error (`dummyindex/context/cli/debt.py:105-116`).

## Open questions

- Do TS and JS `// TODO:` markers need a second prefix set, or do they stay out?
- Only line-leading comments match (`dummyindex/context/domains/debt/harvest.py:70`). Should `x = 1  # TODO: ...` count?
- Should `--write` output feed the drift signal? A stale `.context/debt.md` could then be flagged.
