# Build checklist, dispatch and completion — plan

`confidence: INFERRED`

## Bounded context

This feature owns Markdown task identity, wave selection, equipment routing, declared checks and completion receipts. It emits work for the host. It does not run agents or judge their work.

| Boundary | Source |
|---|---|
| Parse IDs, groups, markers and selectors, then mutate under the project lock | `dummyindex/context/domains/buildloop/checklist.py:52-386` |
| Run a declared check and kill its process tree | `dummyindex/context/domains/buildloop/check_runner.py:59-190`, `dummyindex/context/domains/buildloop/windows_job.py:57-95` |
| Run, record and validate before the tick, and record a GATE ruling | `dummyindex/context/domains/buildloop/receipts.py:26-219` |
| Lint plan-time defects and live steps | `dummyindex/context/domains/buildloop/checklist_lint.py:22-79` |
| Select an equipment capability | `dummyindex/context/domains/buildloop/mapping.py:327-373` |
| Turn gates, tags and capabilities into dispatch records | `dummyindex/context/cli/build_loop/waves.py:215-314` |
| Parse verb flags and route each verb | `dummyindex/context/cli/build_loop/dispatch.py:80-274` |
| Bound task and result envelopes | `dummyindex/context/domains/buildloop/envelopes.py:10-127` |

## Control flow

1. **Parse and select.** `parse_checklist` derives `ChecklistItem` records. `next_wave` returns the open items of the first open group. A `## Wave N` heading groups items, and a flat list stays serial. Deferred items never enter the frontier (`dummyindex/context/domains/buildloop/checklist.py:65-150`).
2. **Dispatch records.** `--next` and `--next-wave` refuse live steps first. The CLI keeps eight items and trims to 65,536 bytes. A gate stays main-session work (`dummyindex/context/cli/build_loop/waves.py:239-291`, `dummyindex/context/cli/build_loop/waves.py:506-546`).
3. **Run, record, tick.** `_run_and_tick` runs the check outside the lock. It retakes the lock and refuses if the item changed. It stores the record, then ticks. A failed check stores its record and exits 1. A record may outlive a failed tick, because the two writes are separate (`dummyindex/context/domains/buildloop/receipts.py:53-87`).
4. **Defer.** `defer_item` keeps the box open and appends a marker. Closeout carries the item (`dummyindex/context/domains/buildloop/checklist.py:324-331`, `dummyindex/context/domains/proposals/closeout.py:341-359`).

## Dependencies

Upstream inputs are the proposal Markdown, routing metadata and the equip manifest. `task_binding` reads the capability body and policy files (`dummyindex/context/domains/buildloop/envelopes.py:49-127`). `checklist_root` gives `_mutation_lock` and `_run_and_tick` one root rule: the parent of the nearest `.context` ancestor, else `BuildLoopError` (`dummyindex/context/domains/buildloop/checklist.py:358-363`). `record_ruling` stores a GATE ruling under that lock (`dummyindex/context/domains/buildloop/receipts.py:90-111`). `_mutation_lock` retries `project_lock` for five seconds. `project_lock` raises `EvolveError` when `evolve.lock` is held (`dummyindex/context/domains/buildloop/checklist.py:366-386`, `dummyindex/context/shared/guard.py:40-62`).

## Decisions and tradeoffs

- Explicit IDs survive text edits. Fallback IDs hash the original text. `index:N` stays a positional escape hatch (`dummyindex/context/domains/buildloop/checklist.py:52-62`, `dummyindex/context/domains/buildloop/checklist.py:159-215`).
- The check runs outside the lock. Other ticks wait five seconds at most (`dummyindex/context/domains/buildloop/receipts.py:56`).
- Windows never uses `cmd.exe`. A Job Object kills orphaned grandchildren (`dummyindex/context/domains/buildloop/check_runner.py:94-127`, `dummyindex/context/domains/buildloop/windows_job.py:57-95`).
- Evidence cannot live in disposable proposal, audit or cache paths (`dummyindex/context/domains/buildloop/receipts.py:192-197`).
- `via agent:<name>`, or a known bare agent name, makes a subagent unit (`dummyindex/context/domains/buildloop/models.py:54-75`). `waves` reports a bare-name upgrade as `upgrade_note` (`dummyindex/context/cli/build_loop/waves.py:189,211`). The proposal `routing` block maps three roles (`dummyindex/context/domains/buildloop/routing.py:24`).

## Verification seam

`tests/context/domains/test_buildloop_check_runner.py:89-102` pins the measured record. `tests/context/domains/test_buildloop_deferred.py:126-146` pins defer. `tests/context/domains/test_buildloop_receipt_check.py:74-93` pins the receipt rule. `tests/context/domains/test_buildloop_lint_structural.py:40-60` pins lint. `tests/test_skills_build_autonomy.py:17-52` pins the skill text. `tests/context/domains/test_buildloop_checklist_root.py:21-55` pins the root rule. `tests/context/domains/test_buildloop_ruling.py:17-66` pins the ruling.
