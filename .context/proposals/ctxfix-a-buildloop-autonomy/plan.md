# Plan — Build loop autonomy: deferred checklist items, structural lint, non-blocking via failures, check-bound receipts

> Read `spec.md` first: its `## Decisions` and `## Contracts` are binding.
> Paths are repo-relative. `BL` = `dummyindex/context/domains/buildloop/`.
> TDD: write the new test file first, see it fail, then change the code.
>
> Run every command from the repo root with the repo venv (`.venv/Scripts/python`). The installed `dummyindex` CLI does not see these changes.
> Keep code comments short (why, not what). No new dependencies.

## Task a1-deferred-core — item kind, markers, open/deferred predicates, `defer_item`

Files: `BL/models.py`, `BL/checklist.py`, `BL/__init__.py`. New test: `tests/context/domains/test_buildloop_deferred.py`.

Reuse: `_item_identity`, `_rewrite_item_line`, `_mutation_lock`, `_resolve_index`, `skip_item` (pattern to copy), `dataclasses.replace`.

1. Tests first (`@pytest.mark.unit`, `tmp_path` checklists, the same style as `tests/context/domains/test_build_stable_ids.py`):
   - untyped item → `kind is ItemKind.AUTO`, `check is None`, `defer_reason is None`.
   - `- [ ] Add parser <!-- check: .venv/Scripts/python -m pytest tests/x.py -q -->` → `check == ".venv/Scripts/python -m pytest tests/x.py -q"`; the marker stays in `text`.
   - `- [ ] Publish wheel <!-- deferred: needs registry login -->` → `kind is ItemKind.DEFERRED`, `defer_reason == "needs registry login"`.
   - `- [ ] Review diff — via /code-review <!-- check: git diff --stat -->` → `via == "/code-review"`.
   - `**GATE** Decide X` → `gate is True`, `kind is ItemKind.AUTO`.
   - `next_wave`: `## Wave 1` = [deferred D, open A], `## Wave 2` = [B] → `(A,)`. After `flip_item(A)` → `(B,)`. A checklist of only deferred + ticked → `()`.
   - `open_items` / `deferred_items` split a mixed checklist correctly.
   - `defer_item(path, item_id, "needs paid API")`: returned item is deferred; re-parse gives the same `item_id`; the line still starts `- [ ]` and ends with ` <!-- deferred: needs paid API -->`; a second call leaves the file bytes unchanged; an explicit `<!-- task:t1 -->` item keeps id `t1`.
   - `defer_item` raises `BuildLoopError` on: empty/whitespace reason, reason containing `-->`, an already ticked item.
   - `flip_item` ticks a deferred item.
   - `flip_item` on an open item with a non-empty `check` raises `BuildLoopError` matching `declares a check`. On an already ticked item with a check, it returns the item (idempotent, no error).
2. `BL/models.py`: add `class ItemKind(str, Enum)` (`AUTO = "auto"`, `DEFERRED = "deferred"`). Add to `ChecklistItem`, after `item_id`: `kind: ItemKind = ItemKind.AUTO`, `check: str | None = None`, `defer_reason: str | None = None`.
3. `BL/checklist.py`:
   - Add regexes: `_CHECK_RE = re.compile(r"<!--\s*check:\s*(.*?)\s*-->")`, `_DEFERRED_RE = re.compile(r"\s*<!--\s*deferred:\s*(.*?)\s*-->")`, `_COMMENT_RE = re.compile(r"\s*<!--.*?-->")`.
   - `_item_identity`: compute `original` as `_DEFERRED_RE.sub("", text.split(" — skipped:", 1)[0]).strip()` (a runtime defer keeps the ID).
   - `parse_checklist`: `via_match = _VIA_RE.search(_COMMENT_RE.sub("", text))`. Set `kind`, `check` (`group(1)` or `None`), `defer_reason` (`group(1)` or `None`) from the two new regexes.
   - Add `open_items(items)` and `deferred_items(items)` (spec contracts).
   - `next_wave`: use `open_items`. Return the open items sharing the first open item's group. Update the docstring.
   - `_flip_item_unlocked` is shared with receipts, so do NOT put the check refusal there. In `flip_item`, inside the lock, parse and resolve. If the target is open and `target.check` is truthy, raise `BuildLoopError("item declares a check; tick it with --receipt carrying check.command and check.exit_code")`. Else call `_flip_item_unlocked`.
   - Add `defer_item(path, key, reason)` modelled on `skip_item`: collapse whitespace; refuse empty or `-->`; under `_mutation_lock`: parse, resolve, refuse `target.done`, return `target` if already deferred, else `_rewrite_item_line(path, idx, mark=" ", suffix=f" <!-- deferred: {clean} -->")` and return `replace(target, kind=ItemKind.DEFERRED, defer_reason=clean, text=f"{target.text} <!-- deferred: {clean} -->")`.
   - Update the module docstring (one line on the two markers).
4. `BL/__init__.py`: export `ItemKind`, `open_items`, `deferred_items`, `defer_item`. Add them to `__all__`.

Check: `.venv/Scripts/python -m pytest tests/context/domains/test_buildloop_deferred.py tests/context/domains/test_build_loop.py tests/context/domains/test_build_stable_ids.py tests/context/domains/test_build_loop_routing.py -q`

## Task a2-lint — structural plan-time lint

Files: `BL/checklist_lint.py`. New test: `tests/context/domains/test_buildloop_lint_structural.py`.

Reuse: `live_items`, `_LIVE_RE`, `_LIVE_OK_RE`, `ItemKind`, `dummyindex.context.domains.docguard.citations.cites_disposable`.

1. Tests first: each spec lint rule gets one positive and one negative case; ticked items are never reported; `live_items` returns `()` for `- [ ] Live test against production <!-- deferred: needs prod credentials -->`; a typed clean checklist (every item has a check, or a reasoned deferred marker) gives `()`.
2. `live_items`: add `and it.kind is not ItemKind.DEFERRED` to the filter.
3. Add `lint_items(items) -> tuple[tuple[ChecklistItem, str], ...]`. Loop over `it` with `not it.done`:
   - `it.gate` → `"GATE item: decide it now and record the ruling under ## Decisions in spec.md, or mark it <!-- deferred: <reason> -->"`.
   - deferred: empty `defer_reason` → `"deferred item has no reason"`. `cites_disposable(it.text)` → `"deferred item cites a .context/proposals or .context/audits path; closeout cannot carry it"`. Then `continue`.
   - auto: not `it.check` → `"auto item has no <!-- check: <command> -->"`; `live_items((it,))` → `"live or manual step: mark it <!-- deferred: <reason> -->"`.
4. Update the module docstring: plan-time structural lint plus the build-time live-step backstop.

Check: `.venv/Scripts/python -m pytest tests/context/domains/test_buildloop_lint_structural.py tests/context/domains/test_checklist_lint.py -q`

## Task a3-receipt-check — receipts bind the declared check

Files: `BL/receipts.py`. New test: `tests/context/domains/test_buildloop_receipt_check.py`.

Reuse: `validate_receipt`, `check_with_receipt`. Copy the fixture from `tests/context/domains/test_build_stable_ids.py::test_receipt_rejects_changed_artifacts_and_preserves_task_identity` (monkeypatch `dummyindex.context.domains.buildloop.receipts.head_commit`, checklist under `tmp_path/.context/proposals/work/`).

1. Tests first: item with `<!-- check: pytest tests/a.py -->`:
   - receipt with `"check": {"command": "pytest tests/a.py", "exit_code": 0}` ticks. `checks.json` stores the `check` block.
   - no `check` → `BuildLoopError`, box stays open.
   - `exit_code: 1` → error matching `failed`.
   - different command → error matching `differs`.
   - `exit_code: "0"` or `True` → error matching `check must be`.
   - legacy item (no marker) + receipt with no `check` → ticks (back-compat).
2. In `validate_receipt`, after the evidence check and before the artifact loop, add the spec "Receipts" rules. Use `type(x) is int` for `exit_code`.

Check: `.venv/Scripts/python -m pytest tests/context/domains/test_buildloop_receipt_check.py tests/context/domains/test_build_stable_ids.py -q`

## Task a4-closeout-deferred — closeout carries deferred items

Files: `dummyindex/context/domains/proposals/closeout.py`, `dummyindex/context/domains/proposals/draft.py`. New test: `tests/context/domains/test_proposals_deferred_closeout.py`.

Reuse: `_close`, `_verification`, `_pending`, `_proposal_state`, `parse_checklist`, `deferred_items`, `open_items`. Copy the fixture of `tests/context/domains/test_build_loop.py::test_closeout_moves_flagged_live_item_unchanged` (monkeypatch `dummyindex.context.domains.proposals.closeout.head_commit` → `"rev"`, and a manifest with `state`, `source_commit`, `reviewed_files`, `discarded`). Pass `after_closeout=None`.

1. Tests first:
   - checklist `- [x] Implement\n- [ ] Publish wheel <!-- deferred: needs registry login -->\n`, manifest with NO `pending_verification` → closeout succeeds; receipt `pending_verification` has one row with the deferred item's `task_id`, its text as `description`, `reason == "needs registry login"`; the line is gone from `checklist.md`; `proposal.json` status is `done`.
   - same, but the manifest already names that `task_id` → exactly one row (no duplicate).
   - an open non-deferred item still raises `CloseoutError` matching `checklist is incomplete`.
   - `draft_manifest` on the deferred-only workspace → `state == "implemented"`, `disposition == "completed"`.
2. `closeout.py`: add `_carry_deferred(workspace, manifest) -> dict` (spec contract). Return the manifest unchanged in three cases: there is no checklist, `pending_verification` is not a list, or nothing is added. In `_close`, call it for `kind == "proposal"` right before `_verification(...)`.
3. `draft.py`: `_checklist_done` returns `total > 0 and not open_items(items)`. Import `open_items` from `..buildloop.checklist`.

Check: `.venv/Scripts/python -m pytest tests/context/domains/test_proposals_deferred_closeout.py tests/context/domains/test_closeout.py tests/context/domains/test_closeout_draft.py tests/context/domains/test_build_loop.py -q`

## Task a5-liveness-status — liveness ignores deferred; `mark_in_progress` writer

Files: `dummyindex/context/domains/gc/liveness.py`, `dummyindex/context/domains/proposals/store.py`. New test: `tests/context/domains/test_buildloop_liveness.py`.

Reuse: `_liveness_block`, `_checklist_partial`, `open_items`, `set_routing` (copy its raw-JSON merge), `write_text_atomic`, `proposal_dir`, `validate_slug`.

1. Tests first:
   - `planned` proposal, checklist `- [x] A\n- [ ] B <!-- deferred: needs prod key -->\n` → `_liveness_block(target) is None`.
   - same with an open auto item → `"in-flight (checklist partial)"`.
   - `in_progress` status → `"in-flight (status in_progress)"` (guard kept).
   - `mark_in_progress`: `planned` → `in_progress`, returns `True`, and a `routing` block survives. No `status` key → `in_progress`. `done` stays `done` and returns `False`. Absent `proposal.json` → `False`. Corrupt JSON → `False`, no exception.
2. `liveness.py`: `_checklist_partial` returns `bool(open_items(items))` (keep the try/except and the absent-file branch). Update both docstrings: deferred items are not in-flight.
3. `store.py`: add `mark_in_progress(context_dir, slug) -> bool` beside `set_routing` (spec contract). It must never raise after a successful tick. Catch `OSError`, `ValueError` and `ProposalError` (the base of `ProposalSlugError` from `validate_slug`), then return `False`. A non-dict payload returns `False`. Add a test with an invalid slug (`"../x"`) → `False`. Do NOT touch `_checklist_template`.

Check: `.venv/Scripts/python -m pytest tests/context/domains/test_buildloop_liveness.py tests/context/domains/gc/test_delete.py tests/context/domains/gc/test_equipment_candidates.py tests/context/cli/test_gc_cli.py tests/context/domains/test_propose.py -q`

## Task a6-cli-verbs — `--defer`, `--lint`, status, frontier, instructions, in_progress hook

Files: `dummyindex/context/cli/build_loop/dispatch.py`, `dummyindex/context/cli/build_loop/waves.py`. New test: `tests/context/cli/test_build_cli_deferred.py`.

Reuse: `pull_flag_value`, `usage_error`, `_do_skip` (pattern for `_do_defer`), `_print_all_done`, `_refuse_live_items`, `_via_instruction`, `_GATE_INSTRUCTION`, `open_items`, `deferred_items`, `defer_item`, `lint_items`, `mark_in_progress`. Test via `dummyindex.context.cli.build_loop.run(["--proposal", slug, "--root", str(root), ...])` + `capsys`, as `tests/context/domains/test_build_loop.py::_build` does. Fixture: `.context/proposals/<slug>/` with `checklist.md`, `spec.md`, `plan.md`, and a `proposal.json` `{"slug": slug, "status": "planned"}` where a test needs it.

1. Tests first:
   - legacy untyped two-wave checklist → `--next-wave --json` exit 0, wave 1 items only.
   - wave 1 `Build parser`, wave 2 `Live test against production` → `--next-wave` exit 2 and stderr names `--defer`. `--defer <wave-2 task_id> --reason "needs prod creds"` gives exit 0. `--next-wave --json` gives exit 0 with `Build parser`.
   - only deferred items left → `--next-wave --json` has `complete: true` and one `deferred` row. `--status --json` has `complete: true` and the same row. Text `--status` contains `1 deferred`.
   - `--next --json` skips a deferred first item.
   - `--defer` without `--reason` → usage error (exit 2). `--reason` with no `--skip`/`--defer` → usage error.
   - `--lint` on a GATE / no-check checklist → exit 2, one line per problem with the task ID. `--lint --json` → `ok: false`. A typed clean checklist → exit 0, `ok: true`.
   - `--check <id>` on an item with a check and no receipt → exit 2, stderr `declares a check`.
   - first successful `--check` on a legacy item → `proposal.json` status `in_progress`. `--skip` and `--defer` do the same. A `done` proposal stays `done`.
   - a binding via item payload `instruction` contains `--defer`, `never substitute` and `not a hint`, not `STOP`. A GATE item payload `instruction` contains `GATE`, `never dispatch`, `decisions` and `--defer`, and not `with the user`.
2. `waves.py`:
   - `do_next`: `pending = next(iter(open_items(items)), None)`.
   - `_print_all_done(proposal, verb, *, as_json, deferred=())`: JSON adds `"deferred": [{"task_id": it.item_id, "text": it.text, "reason": it.defer_reason}]`. Text mode adds `"<n> deferred item(s): closeout carries them into pending_verification."` when `n > 0`. Both verbs pass `deferred_items(items)`.
   - `_refuse_live_items(items, proposal)`: message names `dummyindex context build --proposal <proposal> --defer <task_id> --reason "<why>"`. Keep `live-ok` in the message. Keep the `  #<i> <text>` lines.
   - `_via_instruction(tool)`: return the text below. Existing tests need the words `binding` and `not a hint` (`tests/context/domains/test_build_loop_routing.py:412-413,429`, `tests/context/cli/test_waves_upgrade.py:138`).

     ```text
     run `<tool>` from the main session — the `— via` tag is a binding directive, not a hint. If the tool is unavailable or fails, leave the item unticked, defer it with `--defer <task_id> --reason "<tool> unavailable: <error>"`, and continue; never substitute hand-written output.
     ```
   - `_GATE_INSTRUCTION`: use the text below.

     ```text
     GATE — a legacy decision item: never dispatch it to a subagent. Decide it in this session (consult the `decisions` routing model when set), record the ruling under ## Decisions in spec.md, then tick it. If it needs a human action, defer it with `--defer <task_id> --reason "…"`. Never wait for the user.
     ```
   - Update the module docstring (deferred items, `deferred` key).
3. `dispatch.py`:
   - Pull `defer` with `pull_flag_value`. Add `want_lint = "--lint" in rest`.
   - `--reason` requires `--skip` or `--defer`. `--defer` requires a non-empty `--reason`.
   - Add `--defer` and `--lint` to the verb count and both usage messages.
   - Mutation verbs: run `_do_check` / `_do_skip` / new `_do_defer`. On exit 0, call `mark_in_progress(context_dir, proposal)`. Return the exit code.
   - `_do_defer(checklist_path, key, reason)`: like `_do_skip`. It prints `build defer: [ ] #<i> <text>`.
   - `_do_lint(items, proposal, *, as_json)`: spec CLI contract.
   - `_do_status`: `complete = total > 0 and not open_items(items)`. JSON adds `deferred`. Text appends `, <n> deferred` when `n > 0`.
   - Update the module docstring verb list.

Check: `.venv/Scripts/python -m pytest tests/context/cli/test_build_cli_deferred.py tests/context/domains/test_build_loop.py tests/context/domains/test_build_loop_routing.py tests/context/cli/test_waves_upgrade.py tests/context/cli/test_cli_doc_sync.py -q`

## Task a7-plan-skill — plan skill writes typed, autonomous checklists

Files: `dummyindex/skills/plan/SKILL.md`, `tests/test_skills_doc_hygiene.py`.

Write in ASD-STE100 English (short sentences, one instruction per sentence). Keep every phrase that other hygiene tests assert (`two tag`, `— via agent:<name>`, `Never write\n     a bare generated-agent name after a plain \`— via\``, `dispatches as a subagent unit`, `No live-testing items`, `live-ok`, `before editing it`, `never replace unread content blindly`, `equip apply --for-proposal`).

1. Tests first in `tests/test_skills_doc_hygiene.py`:
   - Replace `test_plan_skill_keeps_open_decisions_out_of_checklist`: asserts `Open decisions never become`, `## Decisions`, `<!-- check:`, `<!-- deferred:`, `--lint`; asserts `**GATE**`, `and ask the user` and `escalates to the user` are absent (the new text may say "never wait for the user").
   - Edit `test_plan_skill_step8_assertion_is_two_class`: replace the `` `**GATE**` items and *binding* via-tagged items `` assert with `binding* via-tagged items`; keep the other two asserts.
2. `SKILL.md` step 8, "Open decisions" bullet: the planner decides each open question and records it under `## Decisions` in `spec.md`; it never waits for the user; it never writes a GATE item. Add a "Typed items" bullet: every item ends with `<!-- check: <command> -->`, or `<!-- deferred: <reason> -->` for work outside the agent's reach (spec decision 10); a deferred item is a leaf and cites no disposable path. Add a run step: `dummyindex context build --proposal <slug> --lint`, fix until exit 0. Add a check marker to each example item. Keep the binding-tag sentence that says these tags are `dispatch: main-session`.
3. Discipline section: "No live-testing items" → a live step becomes a deferred item (keep `live-ok` for false positives). The "Stop and report if blocked" rule → decide or defer. A failing check of your own code is fixed, never deferred.

Check: `.venv/Scripts/python -m pytest tests/test_skills_doc_hygiene.py -q`

## Task a8-build-skill — build skill defers instead of stopping

Files: `dummyindex/skills/build/SKILL.md`. New test: `tests/test_skills_build_autonomy.py`.

Keep every phrase that `tests/test_skills_doc_hygiene.py` asserts on the build skill:

- `Substitution is a build failure`, `BINDING routing`, `the tool ran and produced the result`, `canvas-to-code` absent, `main-session`, `GATE`, `never`
- `models: implementer=<x> auditor=<y> decisions=<z>`, `--route k=v`, `"routing"`, `upgrade_note`
- `invocation >\n     proposal > unset`, `read \`role_path\``, `include the full capability mandate`
- `only the policies that this session selected`, `Never stop solely because Claude equipment is missing`, `sanctioned seam on every host`.

1. Tests first (`tests/test_skills_build_autonomy.py`). Use `@pytest.mark.unit`. Every test name starts with `test_build_skill_`. Read the file as `tests/test_skills_doc_hygiene.py::_build_skill` does. Assert `--defer`, `deferred`, `pending_verification`, `"check"` with `exit_code`, and `decisions` model for GATE. Assert `leave the item **unticked**, **STOP**` is absent and `a decision the user must make` is absent.
2. Step 3 binding-tag rule: tool unavailable or failing → leave unticked, `--defer` with the reason, continue. Keep the no-substitution rule.
3. Step 4: a blocker outside the agent's reach (spec decision 10) → `--defer`, continue. An own failing check → keep fixing, never tick, and never start the next wave over an open non-deferred item.
4. Step 5: a receipt for an item with `<!-- check: … -->` carries `"check": {"command": "<declared command>", "exit_code": 0}`; a bare `--check` on such an item is refused.
5. Step 6 / 6c: `--status` is complete when only deferred items remain. Closeout carries them into `pending_verification` automatically.
6. Discipline: "Stop on block" → "Defer, do not wait". GATE bullet → spec decision 3. CLI reference: add `--defer` and `--lint`.

Check: `.venv/Scripts/python -m pytest tests/test_skills_build_autonomy.py tests/test_skills_doc_hygiene.py -k build -q` (`-k build` keeps a7's parallel edits to the plan-skill tests out of this check. Task a9 runs the whole file).

## Task a9-sweep — lane test sweep

No file changes. Run the check. On a failure, fix the owning task's files (never another lane's file) and re-run.

Check: `.venv/Scripts/python -m pytest tests/context/domains/test_buildloop_deferred.py tests/context/domains/test_buildloop_lint_structural.py tests/context/domains/test_buildloop_receipt_check.py tests/context/domains/test_proposals_deferred_closeout.py tests/context/domains/test_buildloop_liveness.py tests/context/cli/test_build_cli_deferred.py tests/test_skills_build_autonomy.py tests/test_skills_doc_hygiene.py tests/context/domains/test_build_loop.py tests/context/domains/test_build_loop_routing.py tests/context/domains/test_build_stable_ids.py tests/context/domains/test_checklist_lint.py tests/context/domains/test_closeout.py tests/context/domains/test_closeout_draft.py tests/context/domains/test_propose.py tests/context/domains/gc tests/context/cli/test_waves_upgrade.py tests/context/cli/test_gc_cli.py tests/context/cli/test_closeout_exit_codes.py tests/context/cli/test_cli_doc_sync.py -q`

## Task a10-ruff — lint the changed packages

Check: `.venv/Scripts/ruff check dummyindex/context/domains/buildloop dummyindex/context/cli/build_loop dummyindex/context/domains/proposals dummyindex/context/domains/gc/liveness.py`

## Task a11-selflint — the new lint accepts this checklist

Check: `.venv/Scripts/python -m dummyindex context build --proposal ctxfix-a-buildloop-autonomy --lint`

## Self-hosting notes

- This checklist runs on the code it changes. Every item has an explicit `<!-- task:ID -->` and a `<!-- check: … -->` marker, so the old and the new parser give the same IDs.
- After a1 lands, a bare `--check` on these items is refused. Tick each with `--receipt <file>`. Commit the item's code first, then write the receipt:

  ```json
  {
    "task_id": "<task_id from the frontier, e.g. a2-lint>",
    "task_sha256": "<sha256 hex of the item text exactly as the frontier prints it, check marker included>",
    "source_commit": "<git rev-parse HEAD at tick time>",
    "state": "verified",
    "artifacts": [{"path": "<repo-relative changed file>", "sha256": "<sha256 hex of its current bytes>"}],
    "evidence": [{"path": "<repo-relative test file that ran>", "sha256": "<sha256 hex>"}],
    "check": {"command": "<the item's check marker command, verbatim>", "exit_code": 0}
  }
  ```

  Keep the receipt file and any evidence outside `.context/proposals/`, `.context/audits/` and `.context/cache/` (for example under `D:/temp/ctxfix/`). Another lane's commit moves HEAD: a receipt with an old `source_commit` is refused, so regenerate it at tick time.
- After a6 lands, the first tick moves this proposal to `in_progress`. Closeout moves it to `done`.

## Critique round (inline, one pass)

- Changed: the bare-tick refusal moved into `flip_item` (domain, not CLI) so receipts keep `_flip_item_unlocked`. `in_progress` is written, not deleted (manager ruling). `_checklist_template` left byte-identical (GC scaffold detection). Task a8 asserts a real current phrase is gone.
- Left: the live-step scan stays all-items (fail fast, and `--defer` makes its fix runnable). The CLI records checks but does not run them. `build/SKILL.md` still asks for a missing slug (not in this lane's cards).
