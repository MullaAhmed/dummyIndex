# Feature: Technical-debt ledger

confidence: INFERRED

The feature harvests deliberate **debt markers** from the Python source of a repo into a deterministic ledger. Every path is repo-relative. The ledger adds an *intent* signal beside the mtime and commit drift signals (`community-8`). It ports the ponytail `ponytail-debt` mechanism onto the rationale-extraction seam of dummyindex.

## Intent

Ingest already extracts rationale-comment prefixes (`dummyindex/context/pipeline/extract/python_rationale.py:19`). This feature adds the missing *ledger* view. It collects every `# TODO:`, `# FIXME:`, `# HACK:`, and `# DEBT:` marker. It flags the markers that name no upgrade trigger as the rot-risk class. Deferred work then never becomes permanent in silence. The harvest is pure, read-only, and deterministic. No LLM takes part (`dummyindex/context/cli/debt.py:1-8`).

## User-visible behavior

`dummyindex context debt [path] [--root DIR] [--write] [--json]` prints a per-file, path-sorted ledger (`dummyindex/context/cli/debt.py:21-55`).

- **Default.** It prints the markdown ledger to stdout and persists nothing (`dummyindex/context/cli/debt.py:54`).
- **`--write`.** It also writes the markdown ledger to `.context/debt.md` and creates the context dir when it is absent (`dummyindex/context/cli/debt.py:51-52,105-116`). The file is always the markdown view, also when stdout is JSON.
- **`--json`.** It prints `DebtLedger.to_dict()` as indented JSON instead of markdown (`dummyindex/context/cli/debt.py:54,98-102`).
- **Unknown flag.** It prints `error: unknown argument(s) for` the `debt` command to stderr and exits 2 (`dummyindex/context/cli/debt.py:38-43`).
- **Empty ledger.** It prints a fixed no-debt message under the `# debt ledger` heading (`dummyindex/context/cli/debt.py:65-66`).

A rerun on an unchanged tree is byte-identical. Every rendered row is repo-relative POSIX, so no home directory leaks.

## Contracts

- **`harvest_debt(project_root) -> DebtLedger`** (`dummyindex/context/domains/debt/harvest.py:24-47`) is pure, read-only, and deterministic. It enumerates `.py` files only, taken from `detect()` under `files["code"]` (`dummyindex/context/domains/debt/harvest.py:27-33`). `detect()` skips linked paths unless the caller asks to follow them (`dummyindex/context/pipeline/io/detect.py:527-536`). The harvester makes each path repo-relative through `drift._rel_or_none` (`dummyindex/context/drift.py:529-534`). It sorts rows by `(rel_path, line)` (`dummyindex/context/domains/debt/harvest.py:46`). It skips an unreadable or non-UTF-8 file with no error (`dummyindex/context/domains/debt/harvest.py:38-43`).
- **True comment lines only.** A marker counts when the stripped line starts with a prefix (`dummyindex/context/domains/debt/harvest.py:62-72`). A marker in the middle of a line, such as inside a string, does not count. A string line that itself starts with a prefix is not told apart.
- **`DEBT_PREFIXES`** comes from `dummyindex/context/pipeline/extract/python_rationale.py:19` and holds the four prefixes. It is the one source, shared with rationale extraction (`dummyindex/context/domains/debt/harvest.py:14`).
- **Structured form.** `# DEBT: <ceiling>; upgrade: <trigger>` splits on the first `; upgrade:` (`dummyindex/context/domains/debt/harvest.py:86-98`).
- **The `no-trigger` rule** (`dummyindex/context/domains/debt/harvest.py:75-103`). A plain `TODO`, `FIXME`, or `HACK` is `no_trigger=True`. A `# DEBT:` with no `upgrade:` clause is too, and so is one with an empty clause. A malformed marker never raises. `no_trigger` is `True` exactly when `trigger is None`. The `M` in the tally `N markers, M with no trigger.` equals `no_trigger_count` (`dummyindex/context/cli/debt.py:79-80`).
- **`DebtRow` and `DebtLedger`** are frozen dataclasses (`dummyindex/context/domains/debt/models.py:14-61`). `total` and `no_trigger_count` are computed properties (`dummyindex/context/domains/debt/models.py:48-54`). `to_dict` gives a stable key order (`dummyindex/context/domains/debt/models.py:31-39,56-61`).
- **The CLI** is a flat `run(args) -> int`. It is registered as `ContextSubcommand.DEBT` (`dummyindex/context/enums.py:155`) and dispatched at `dummyindex/context/cli/__init__.py:167`.

## Examples

A structured `# DEBT:` line with an upgrade trigger:

```python
# DEBT: linear scan is fine under 10k rows; upgrade: switch to an index when N > 10k
```

It renders as a triggered row:

```
- src/scan.py:42 — linear scan is fine under 10k rows. upgrade: switch to an index when N > 10k.
```

A plain marker with no trigger:

```python
# TODO: handle the empty-input case
```

It renders with the `no-trigger` tag:

```
- src/scan.py:7 — handle the empty-input case. no-trigger.
```

A clean repo prints `_No debt markers found in the repo's Python source._` (`dummyindex/context/cli/debt.py:66`).

## Tests

`tests/context/domains/debt/test_harvest.py` covers parsing, the no-trigger rule, the Python-only scope, repo-relative paths, determinism, and the skip of an unreadable file. `tests/context/cli/test_debt_cli.py` covers stdout, `--write`, `--json`, the clean-repo message, byte-identical reruns, and the absence of absolute paths.
