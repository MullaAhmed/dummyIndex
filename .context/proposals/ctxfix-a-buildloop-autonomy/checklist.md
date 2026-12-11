# Checklist — Build loop autonomy: deferred checklist items, structural lint, non-blocking via failures, check-bound receipts

> Derived from `plan.md` and the spec's Acceptance. There is one item per task. Details are under the same task ID.
> Every item carries a `<!-- check: … -->` command. Tick with `--receipt` that records `check.command` and `check.exit_code: 0`.
> No live-testing/production steps. No human-only items.

## Wave 1 — item kind and predicates
- [x] a1 Add ItemKind, check/deferred markers, open_items, deferred_items, defer_item (models.py, checklist.py, __init__.py) <!-- task:a1-deferred-core --> <!-- check: .venv/Scripts/python -m pytest tests/context/domains/test_buildloop_deferred.py tests/context/domains/test_build_loop.py tests/context/domains/test_build_stable_ids.py tests/context/domains/test_build_loop_routing.py -q -->

## Wave 2 — domain consumers
- [x] a2 Structural lint_items; live_items exempts deferred (checklist_lint.py) <!-- task:a2-lint --> <!-- check: .venv/Scripts/python -m pytest tests/context/domains/test_buildloop_lint_structural.py tests/context/domains/test_checklist_lint.py -q -->
- [x] a3 Receipts bind the declared check command and exit code (receipts.py) <!-- task:a3-receipt-check --> <!-- check: .venv/Scripts/python -m pytest tests/context/domains/test_buildloop_receipt_check.py tests/context/domains/test_build_stable_ids.py -q -->
- [x] a4 Closeout carries deferred items into pending_verification; draft treats deferred-only as done (closeout.py, draft.py) <!-- task:a4-closeout-deferred --> <!-- check: .venv/Scripts/python -m pytest tests/context/domains/test_proposals_deferred_closeout.py tests/context/domains/test_closeout.py tests/context/domains/test_closeout_draft.py tests/context/domains/test_build_loop.py -q -->
- [x] a5 GC liveness ignores deferred items; add mark_in_progress writer (liveness.py, store.py) <!-- task:a5-liveness-status --> <!-- check: .venv/Scripts/python -m pytest tests/context/domains/test_buildloop_liveness.py tests/context/domains/gc/test_delete.py tests/context/domains/gc/test_equipment_candidates.py tests/context/cli/test_gc_cli.py tests/context/domains/test_propose.py -q -->

## Wave 3 — CLI verbs and skills
- [x] a6 Build CLI: --defer, --lint, deferred-aware next/status, defer-not-stop instructions, in_progress on first tick (dispatch.py, waves.py) <!-- task:a6-cli-verbs --> <!-- check: .venv/Scripts/python -m pytest tests/context/cli/test_build_cli_deferred.py tests/context/domains/test_build_loop.py tests/context/domains/test_build_loop_routing.py tests/context/cli/test_waves_upgrade.py tests/context/cli/test_cli_doc_sync.py -q -->
- [x] a7 Plan skill writes typed items, decides open questions, runs --lint (plan/SKILL.md, test_skills_doc_hygiene.py) <!-- task:a7-plan-skill --> <!-- check: .venv/Scripts/python -m pytest tests/test_skills_doc_hygiene.py -q -->
- [x] a8 Build skill defers blocked and tool-failed items and continues (build/SKILL.md) <!-- task:a8-build-skill --> <!-- check: .venv/Scripts/python -m pytest tests/test_skills_build_autonomy.py tests/test_skills_doc_hygiene.py -k build -q -->

## Wave 4 — acceptance sweep
- [x] a9 Acceptance: full lane test sweep passes <!-- task:a9-sweep --> <!-- check: .venv/Scripts/python -m pytest tests/context/domains/test_buildloop_deferred.py tests/context/domains/test_buildloop_lint_structural.py tests/context/domains/test_buildloop_receipt_check.py tests/context/domains/test_proposals_deferred_closeout.py tests/context/domains/test_buildloop_liveness.py tests/context/cli/test_build_cli_deferred.py tests/test_skills_build_autonomy.py tests/test_skills_doc_hygiene.py tests/context/domains/test_build_loop.py tests/context/domains/test_build_loop_routing.py tests/context/domains/test_build_stable_ids.py tests/context/domains/test_checklist_lint.py tests/context/domains/test_closeout.py tests/context/domains/test_closeout_draft.py tests/context/domains/test_propose.py tests/context/domains/gc tests/context/cli/test_waves_upgrade.py tests/context/cli/test_gc_cli.py tests/context/cli/test_closeout_exit_codes.py tests/context/cli/test_cli_doc_sync.py -q -->

## Wave 5 — static lint
- [x] a10 Acceptance: ruff passes on the changed packages <!-- task:a10-ruff --> <!-- check: .venv/Scripts/ruff check dummyindex/context/domains/buildloop dummyindex/context/cli/build_loop dummyindex/context/domains/proposals dummyindex/context/domains/gc/liveness.py -->

## Wave 6 — self lint
- [x] a11 Acceptance: build --lint accepts this checklist <!-- task:a11-selflint --> <!-- check: .venv/Scripts/python -m dummyindex context build --proposal ctxfix-a-buildloop-autonomy --lint -->
