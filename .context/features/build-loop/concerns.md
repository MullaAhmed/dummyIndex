# Build-loop checklist & waves — concerns

`confidence: INFERRED`

## Data integrity

- `dummyindex/context/domains/buildloop/checklist.py:52-62` — Fallback task IDs hash the wording. Editing the text changes the ID, and a stale receipt is refused. Positional selectors shift after reordering. Use explicit `task:` markers for durable references.
- `dummyindex/context/domains/buildloop/receipts.py:80-86` — `_store` writes `checks.json` before the tick. A failed tick leaves a record beside an open box. A record alone is not completion.
- `dummyindex/context/cli/build_loop/dispatch.py:242-243` — `_record_ruling` rewrites `checks.json` after the lock is released (`dummyindex/context/cli/build_loop/dispatch.py:277-285`). A parallel tick can lose one record.
- `dummyindex/context/domains/buildloop/receipts.py:62` — The code assumes `.context/proposals/<slug>/checklist.md` for the repo root. `_mutation_lock` falls back to the parent folder (`dummyindex/context/domains/buildloop/checklist.py:364-369`). A checklist elsewhere runs checks in the wrong folder or fails with `IndexError`.

## Security

- `dummyindex/context/domains/buildloop/check_runner.py:94-127` — A `<!-- check: -->` marker is a command that runs with the user rights. POSIX uses a shell. A substituted checklist runs arbitrary code. No sandbox exists. Review the checklist before `--check`.
- `dummyindex/context/domains/buildloop/receipts.py:134-177` — Receipt checks bind task ID, text, commit and artifact bytes. They do not authenticate the executor or prove that its tests ran.
- `dummyindex/context/domains/buildloop/envelopes.py:62-75` — Policy paths may be absolute. Their bytes are read before the 8,192-byte limit. A substituted proposal can read an unintended file.

## Product surface

- `dummyindex/context/domains/buildloop/check_runner.py:119-127` — Without Git Bash, a shell-syntax check exits 2. A missing plain program exits 1. A restrictive job can refuse the Job Object. Then `taskkill` misses detached grandchildren (`dummyindex/context/domains/buildloop/windows_job.py:62-75`).
- `dummyindex/context/domains/buildloop/checklist_lint.py:22-41` — Live-step lint is a keyword match on unticked items. Paraphrases pass. A deferred item is exempt.
- `dummyindex/context/cli/build_loop/waves.py:536-546` — A large wave is cut to fit 65,536 bytes. Callers finish the batch and request the frontier again. A returned wave does not prove that every item launched.
