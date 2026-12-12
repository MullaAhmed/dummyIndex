# Feature: Technical-debt ledger

confidence: INFERRED

The feature harvests deliberate **debt markers** from the Python source of a repo into a deterministic ledger. Every path is repo-relative. The ledger adds an *intent* signal beside the mtime and commit drift signals (`community-8`).

## Intent

Ingest already extracts rationale-comment prefixes (`dummyindex/context/pipeline/extract/python_rationale.py:19`). It collects every `# TODO:`, `# FIXME:`, `# HACK:`, and `# DEBT:` marker. It flags the markers that name no upgrade trigger as the rot-risk class. Deferred work then never becomes permanent in silence. The harvest is pure, read-only, and deterministic. No LLM takes part (`dummyindex/context/cli/debt.py:1-8`).

## User-visible behavior

`dummyindex context debt [path] [--root DIR] [--write] [--json]` prints a per-file, path-sorted ledger (`dummyindex/context/cli/debt.py:21-59`).

- **Default.** It prints the markdown ledger to stdout and persists nothing (`dummyindex/context/cli/debt.py:58`).
- **`--write`.** It also writes the markdown ledger to `.context/debt.md` and creates the context dir when it is absent (`dummyindex/context/cli/debt.py:55-56,109-120`). The file is always the markdown view, also when stdout is JSON.
- **`--json`.** It prints `DebtLedger.to_dict()` as indented JSON instead of markdown (`dummyindex/context/cli/debt.py:58,102-106`).
- **Scope.** A `[path]` inside the project limits the scan to that subtree. Any other path scans the whole repo (`dummyindex/context/cli/debt.py:45-50`).
- **Unknown flag.** It prints `error: unknown argument(s) for` the `debt` command to stderr and exits 2 (`dummyindex/context/cli/debt.py:38-43`).
- **Empty ledger.** It prints a fixed no-debt message under the `# debt ledger` heading (`dummyindex/context/cli/debt.py:69-70`).

A rerun on an unchanged tree is byte-identical.

## Contracts

- **`harvest_debt(project_root, *, scan_root=None) -> DebtLedger`** (`dummyindex/context/domains/debt/harvest.py:26-56`) is pure, read-only, and deterministic. It enumerates `.py` files only, taken from `detect()` under `files["code"]` (`dummyindex/context/domains/debt/harvest.py:36-42`). The harvester makes each path repo-relative through `drift._rel_or_none` (`dummyindex/context/drift.py:529-534`). A `scan_root` under `project_root` keeps only the files below it. The walk still starts at `project_root`, so the root ignore files apply (`dummyindex/context/domains/debt/harvest.py:33-36,45`). It sorts rows by `(rel_path, line)` (`dummyindex/context/domains/debt/harvest.py:55`). It skips an unreadable or non-UTF-8 file with no error (`dummyindex/context/domains/debt/harvest.py:47-52`).
- **True comment lines only.** The scan reads Python comment tokens (`dummyindex/context/domains/debt/harvest.py:59-83`). A marker counts when the comment starts its own line and its text starts with a prefix (`dummyindex/context/domains/debt/harvest.py:74-81,86-96`). A marker inside a string literal does not count, also in a multi-line string. A comment after code on the same line does not count. A file that fails to tokenize gives no rows (`dummyindex/context/domains/debt/harvest.py:67-70`).
- **`DEBT_PREFIXES`** comes from `dummyindex/context/pipeline/extract/python_rationale.py:19` and holds the four prefixes. It is the one source, shared with rationale extraction (`dummyindex/context/domains/debt/harvest.py:16`).
- **Structured form.** `# DEBT: <ceiling>; upgrade: <trigger>` splits on the first `; upgrade:` (`dummyindex/context/domains/debt/harvest.py:110-124`).
- **The `no-trigger` rule** (`dummyindex/context/domains/debt/harvest.py:99-138`). A plain `TODO`, `FIXME`, or `HACK` is `no_trigger=True`. A `# DEBT:` with no `upgrade:` clause is too, and so is one with an empty clause. A malformed marker never raises. `no_trigger` is `True` exactly when `trigger is None`.
- **`DebtRow` and `DebtLedger`** are frozen dataclasses (`dummyindex/context/domains/debt/models.py:14-61`). `total` and `no_trigger_count` are computed properties (`dummyindex/context/domains/debt/models.py:48-54`). `to_dict` gives a stable key order (`dummyindex/context/domains/debt/models.py:31-39,56-61`).
- **The CLI** is a flat `run(args) -> int`. It is registered as `ContextSubcommand.DEBT` (`dummyindex/context/enums.py:155`) and dispatched at `dummyindex/context/cli/__init__.py:141`.

## Examples

Two markers, one with a trigger and one without:

```python
# TODO: handle the empty-input case
# DEBT: linear scan is fine under 10k rows; upgrade: switch to an index when N > 10k
```

They render as:

```
- src/scan.py:7 — handle the empty-input case. no-trigger.
- src/scan.py:42 — linear scan is fine under 10k rows. upgrade: switch to an index when N > 10k.
```

## Tests

`tests/context/domains/debt/test_harvest.py` covers parsing, the no-trigger rule, the Python-only scope, repo-relative paths, determinism, the skip of an unreadable file, the string-literal guard, and the `scan_root` scope with the root ignore file. `tests/context/cli/test_debt_cli.py` covers stdout, `--write`, `--json`, the clean-repo message, byte-identical reruns, and the absence of absolute paths, and the relative scope.
