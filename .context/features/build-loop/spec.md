# Build checklist, identity and scoped completion — spec

`confidence: INFERRED`

## Intent

Expose the earliest open wave. Keep each task identity. Separate a ticked box from proof that the work ran.

The host executes and judges tasks. The CLI supplies bounded dispatch records and runs each declared check.

## User-visible behavior

An item may carry `<!-- task:ID -->`, `<!-- check: CMD -->` or `<!-- deferred: WHY -->`. Without a task marker, the ID hashes the original text. A deferral keeps that ID. An empty deferred marker leaves the item open (`dummyindex/context/domains/buildloop/checklist.py:52-62`, `dummyindex/context/domains/buildloop/checklist.py:101-104`).

`build --next` and `--next-wave` skip deferred items. Wave dispatch returns at most eight items and 65,536 bytes. It reports `group_total` and `truncated`. A single oversized item fails. When only deferred items remain, the payload is `complete` and lists them (`dummyindex/context/cli/build_loop/waves.py:517`, `dummyindex/context/cli/build_loop/waves.py:536-546`, `dummyindex/context/cli/build_loop/waves.py:339-375`).

Envelopes stay below 8,192 bytes. A verified envelope needs evidence (`dummyindex/context/domains/buildloop/envelopes.py:10-46`).

`build --check ID` runs the declared command in the repo root. It records exit code and output hash in `checks.json`, then ticks the box. A failure exits 1 and leaves the box open. A timeout kills the process tree after 600 seconds by default. A passing check also ticks a deferred item. A plain tick of an item with a check is refused (`dummyindex/context/domains/buildloop/receipts.py:52-86`, `dummyindex/context/domains/buildloop/check_runner.py:59-91`, `dummyindex/context/domains/buildloop/checklist.py:254-269`).

A receipt never speaks for a declared check. The measured run replaces any claim in it (`dummyindex/context/domains/buildloop/receipts.py:89-115`). On Windows a plain command runs directly. Shell syntax goes to Git Bash, never to `cmd.exe` (`dummyindex/context/domains/buildloop/check_runner.py:94-147`).

`build --defer ID --reason WHY` parks an item. `build --skip` closes it as `- [~]`. Both need a reason. `--defer` also refuses a reason that cites a proposal or audit path. Closeout moves each deferred item into `pending_verification` (`dummyindex/context/domains/buildloop/checklist.py:289-355`, `dummyindex/context/domains/proposals/closeout.py:319-337`).

`build --lint` exits 2 for each unticked item without a check. It also flags every GATE item and every live step, unless the item is deferred (`dummyindex/context/domains/buildloop/checklist_lint.py:44-79`). An unticked live step without `<!-- live-ok: reason -->` also makes `--next` and `--next-wave` exit 2 (`dummyindex/context/cli/build_loop/waves.py:393-407`).

Selectors resolve a task ID first. They accept `index:N`. They reject a number that another item label claims. A unique exact text match beats a substring match. An empty or ambiguous selector fails before any write. An ambiguous error lists five candidates (`dummyindex/context/domains/buildloop/checklist.py:159-215`).

## Contracts

- `parse_checklist(path) -> tuple[ChecklistItem, ...]` parses state, groups, tags, IDs, checks and deferrals (`dummyindex/context/domains/buildloop/checklist.py:65-119`).
- `next_wave(items)` returns the open items of the first open group (`dummyindex/context/domains/buildloop/checklist.py:137-150`).
- `flip_item`, `defer_item` and `skip_item` change one item under the project lock (`dummyindex/context/domains/buildloop/checklist.py:358-383`).
- `check_by_running` and `check_with_receipt` run, record, then tick (`dummyindex/context/domains/buildloop/receipts.py:25-49`).

## Example

Given `Build parser <!-- task:a --> <!-- check: CMD -->`, `build --check a` runs `CMD`. A pass stores exit code 0 and an output hash under `a`. Pinned by `tests/context/domains/test_buildloop_check_runner.py:89-102`.
