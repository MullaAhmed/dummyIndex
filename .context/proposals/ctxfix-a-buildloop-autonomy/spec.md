# Spec — Build loop autonomy: deferred checklist items, structural lint, non-blocking via failures, check-bound receipts

## Intent

An agent must drive a proposal from plan to closeout with no human. Today one open human item stops the whole proposal. Reconcile and closeout then never run, and the GC cannot delete the workspace. The plan skill writes these items on purpose (`**GATE**`, "ask the user").

This change adds a `deferred` item state. A deferred item never blocks a wave, status or closeout. Closeout carries it into `pending_verification`. Plan-time lint makes every other item carry a runnable check. A missing or failed `— via <tool>` defers its item and the build continues.

Audit source: root causes of stale context, finding 1 (build loop). Cards: 3b8e704c, 3ec31766, 735727ae, 916bdce3, 91e67bad, 70700534, 337d6770, 7061263c, c7f44b51.

## Decisions

These were open questions. The planner decided them. Build agents do not reopen them.

1. **Marker syntax.** Use HTML comments, like the existing `<!-- task:ID -->` and `<!-- live-ok: … -->`:
   - `<!-- check: <command> -->` declares the command that proves an `auto` item.
   - `<!-- deferred: <reason> -->` makes the item `deferred`.
   Both stay in `ChecklistItem.text`, so the receipt hash covers them.
2. **Backward compatibility.** An item with no marker parses as `auto` with `check=None`. Build-time verbs (`--next`, `--next-wave`, `--check`, `--skip`, `--status`) keep working on every legacy checklist. Only the new plan-time verb `--lint` demands a check. No code rewrites an existing proposal's `checklist.md`, except the explicit `--defer` verb and the existing closeout move.
3. **Legacy `**GATE**`.** A GATE item stays `auto`, `gate=True`, `dispatch: main-session`. The conductor decides it in the main session (it consults the `decisions` routing model when routing sets one). It records the ruling under `## Decisions` in `spec.md` and ticks the item. If the item needs a human action, the conductor defers it with `--defer`. The conductor never waits for the user.

   New plans contain no GATE items: `--lint` rejects them.
4. **`decisions` routing role.** Keep the key in `ROUTING_KEYS` (existing `proposal.json` files and `--route decisions=` stay valid). Its use is the GATE ruling in decision 3.
5. **Identity.** `item_id` ignores a `<!-- deferred: … -->` marker. A runtime `--defer` therefore keeps the task ID that the frontier printed.
6. **`via` detection** runs on the item text with all HTML comments removed. A marker after `— via <tool>` no longer hides the tag.
7. **Live-step refusal** at build time keeps its all-items scan (fail fast). Deferred items are exempt. The error names `--defer`, which runs at any time, so the named fix is always possible.
8. **Receipts record, not execute.** A receipt may carry `check: {"command": str, "exit_code": int}`. The CLI does not run the command.
9. **`in_progress` status** (manager ruling): write it. The first successful `--check`, `--skip` or `--defer` moves `proposal.json` status from `planned` (or absent) to `in_progress` with a raw-JSON merge. Closeout already moves it to `done` or `superseded`. `domains/gc/recommend.py` keeps its guard unchanged.
10. **Deferral scope.** Defer only work that the agent cannot do. Such work is a human action, paid spend, a live environment, or a missing or failing bound tool. A failing test or check of the agent's own code is not deferrable. The agent keeps fixing it, or reports failure.

## Contracts

### Parsing — `dummyindex/context/domains/buildloop/`

- `models.ItemKind(str, Enum)`: `AUTO = "auto"`, `DEFERRED = "deferred"`.
- `models.ChecklistItem` adds three defaulted fields: `kind: ItemKind = ItemKind.AUTO`, `check: str | None = None`, `defer_reason: str | None = None`.
- `checklist.parse_checklist`: `kind = DEFERRED` iff a `<!-- deferred: … -->` marker exists. `check` is the marker command (`""` for an empty marker). `defer_reason` is the marker reason (`""` for an empty marker).
- `checklist.open_items(items)`: items with `not done` and `kind is not DEFERRED`. This is the one "blocks the build" predicate.
- `checklist.deferred_items(items)`: items with `not done` and `kind is DEFERRED`.
- `checklist.next_wave(items)`: the open items of the first open item's group. Deferred items never enter a frontier.
- `checklist.counts(items)`: unchanged (`ticked`, `total`).
- `checklist.defer_item(path, key, reason) -> ChecklistItem`: under `_mutation_lock`, appends ` <!-- deferred: <reason> -->` to the open item line. The box stays `- [ ]`. Refuses an empty reason, a reason containing `-->`, and a closed item. Returns the item unchanged (no write) if it is already deferred.

### Lint — `checklist_lint.py`

- `live_items(items)`: unchanged, except deferred items are exempt.
- `lint_items(items) -> tuple[tuple[ChecklistItem, str], ...]`: one `(item, problem)` per defect on open or deferred (unticked) items:
  - GATE item → problem.
  - `auto` item with no or empty `check` → problem.
  - `auto` item flagged by `live_items` → problem ("mark it deferred").
  - `deferred` item with empty reason → problem.
  - `deferred` item whose text cites a disposable path (`cites_disposable`) → problem (closeout would refuse it).
  Ticked items are never reported.

### CLI — `dummyindex context build --proposal S …`

- `--defer ITEM --reason WHY`: calls `defer_item`. Prints `build defer: [ ] #<i> <text>`. Exit 0, or 2 on `BuildLoopError`. `--reason` is valid with `--skip` or `--defer` only.
- `--lint [--json]`: runs `lint_items`. Clean → `build lint [S]: ok`, exit 0. Problems → one line per problem `  #<i> <task_id>: <problem>`, exit 2. JSON: `{"proposal", "ok", "problems": [{"index", "task_id", "text", "problem"}]}`.
- `--next`: first open item (deferred skipped). `--next-wave`: `next_wave`.
- All-done payload (`--next`, `--next-wave`): adds `"deferred": [{"task_id", "text", "reason"}]`. Text mode adds one line naming the deferred count and that closeout carries them.
- `--status`: `complete = total > 0 and not open_items(items)`. JSON adds `"deferred"` (same rows). Text: `build status [S]: <done>/<total> done` plus `, <n> deferred` when `n > 0`.
- `--check ITEM` with no `--receipt` on an item whose `check` is non-empty → exit 2: `item declares a check; tick it with --receipt (check.command + check.exit_code)`.
- After a successful `--check`, `--skip` or `--defer`: `mark_in_progress(context_dir, slug)`.
- Live-step refusal: deferred items exempt. The message names `dummyindex context build --proposal <S> --defer <task_id> --reason "<why>"`. Each flagged line prints `  #<i> <text>`.
- Main-session instructions:
  - binding `— via <tool>`: tool missing or failing → leave unticked, `--defer <task_id> --reason "<tool> unavailable: <error>"`, continue. Never substitute.
  - GATE: decision 3. The text keeps the words `GATE` and `never dispatch`.

### Receipts — `receipts.validate_receipt`

- Item `check` non-empty → receipt `check` required. `check.command.strip() == item.check.strip()`. `check.exit_code == 0`.
- Item without check → receipt `check` optional. When present, it must be well-formed and `exit_code == 0`.
- `exit_code` must be a real `int` (`bool` refused).

### Proposals — `dummyindex/context/domains/proposals/`

- `store.mark_in_progress(context_dir, slug) -> bool`: raw-JSON merge like `set_routing`. Writes `"status": "in_progress"` only when status is absent or `"planned"`. Returns `True` when it wrote. Absent or corrupt `proposal.json`, or an invalid slug → `False`, no error (a tick never fails on the status write).
- `closeout._close` (proposal kind): before `_verification`, every deferred item not already named in `pending_verification` is appended as `{"task_id", "description": <text>, "reason": <defer_reason>}`. The existing move removes its line, and `disposition: completed` passes.
- `draft._checklist_done`: `total > 0 and not open_items(items)`.

### GC liveness — `domains/gc/liveness.py`

- `_checklist_partial`: `bool(open_items(items))`. Deferred items do not make a proposal in-flight. The `in_progress` status guard stays.

### Skills

- `dummyindex/skills/plan/SKILL.md` step 8 and "Checklist + spec-led discipline":
  - No GATE items. No "ask the user". The planner decides open questions and records them under `## Decisions` in `spec.md`.
  - Every item carries `<!-- check: <command> -->`, or `<!-- deferred: <reason> -->` for work outside the agent's reach (decision 10). A deferred item is a leaf: no later item depends on it. It cites no `.context/proposals/` or `.context/audits/` path.
  - Run `dummyindex context build --proposal <slug> --lint` after writing the checklist. Fix until exit 0.
  - Keep the phrases `No live-testing items` and `live-ok`. A live step becomes a deferred item.
- `dummyindex/skills/build/SKILL.md`:
  - Binding tool missing or failing: leave unticked, `--defer` with the reason, continue. Keep `Substitution is a build failure`, `BINDING routing`, `the tool ran and produced the result`.
  - Blocked by something outside the agent (decision 10): `--defer`, continue. Own failing check: keep fixing. Never tick. Never start the next wave over an open non-deferred item.
  - Legacy GATE: decision 3. Never wait for the user.
  - Receipts carry `check` for items that declare one.
  - Status complete with deferred items left: closeout carries them into `pending_verification` automatically.

## Out of scope

- Cross-lane edits: `cli/help.py`, `docs/guide/07-cli.md`, `docs/COMMANDS.md`, `domains/gc/signals.py`, `domains/gc/recommend.py`. Listed in the lane report.
- `_checklist_template` in `store.py` stays byte-identical (`gc/signals.py` detects an empty scaffold by byte equality).
- The CLI does not run check commands.
- No rewrite of any existing proposal checklist. Old proposals with open GATE items are parked.
- Reconcile, `reconcile-stamp`, closeout of this proposal and every `.context/` write: the manager schedules them.

## Acceptance

- [ ] A legacy untyped checklist still returns its first wave from `build --next-wave` with exit 0 (`tests/context/cli/test_build_cli_deferred.py`).
- [ ] `next_wave` skips deferred items. A wave whose only open items are deferred does not block the next wave (`tests/context/domains/test_buildloop_deferred.py`).
- [ ] `build --defer` keeps the item's task ID, keeps `- [ ]`, and a later `--check <same id>` succeeds (`test_buildloop_deferred.py`, `test_build_cli_deferred.py`).
- [ ] A wave-2 live step no longer blocks wave 1 once deferred: `--defer` then `--next-wave` exits 0 (`test_build_cli_deferred.py`).
- [ ] `build --lint` exits 2 on a GATE item or an `auto` item with no check. It also exits 2 on a deferred item with no reason and on a live step. It exits 0 on a typed clean checklist (`tests/context/domains/test_buildloop_lint_structural.py`, `test_build_cli_deferred.py`).
- [ ] `--status` reports `complete: true` when only deferred items remain, and lists them (`test_build_cli_deferred.py`).
- [ ] Closeout with `disposition: completed` succeeds when only deferred items remain. The receipt's `pending_verification` holds each one. Their lines leave `checklist.md` (`tests/context/domains/test_proposals_deferred_closeout.py`).
- [ ] GC liveness does not block a `planned` proposal whose only unticked items are deferred (`tests/context/domains/test_buildloop_liveness.py`).
- [ ] The first successful `--check` writes `"status": "in_progress"` and keeps a `routing` block. `done` is never overwritten (`test_buildloop_liveness.py`, `test_build_cli_deferred.py`).
- [ ] A receipt for an item with a declared check is refused without `check`. It is also refused with a different command or a non-zero exit code. A legacy receipt for a legacy item still ticks (`tests/context/domains/test_buildloop_receipt_check.py`).
- [ ] A binding `— via` instruction and the GATE instruction tell the conductor to defer or decide. They never tell the conductor to stop or ask the user (`test_build_cli_deferred.py`).
- [ ] The plan and build skills teach deferred items, `--lint`, `--defer`, and no GATE / ask-the-user items (`tests/test_skills_doc_hygiene.py`, `tests/test_skills_build_autonomy.py`).
- [ ] All existing build-loop, closeout, liveness and skill-hygiene tests still pass.

<!-- dummyindex:consistency:begin -->
## Consistency

**Related features:**

- `build-loop`
- `build-loop`
- `reality-check`

**Conventions to honor:**

- `conventions/coding-practices.md`
- `conventions/data-access.md`
- `conventions/folder-organization.md`
- `conventions/naming.md`
- `conventions/testing.md`

<!-- dummyindex:consistency:end -->
