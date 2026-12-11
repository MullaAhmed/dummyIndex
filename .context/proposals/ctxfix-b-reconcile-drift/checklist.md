# Checklist — Lane B: per-feature committed doc basis, proof-based reconcile stamp, content-based drift

> Each item is one task of `plan.md`. Follow that task exactly, TDD first.
> Tick `- [x]` only after its check command passes. Never run
> `reconcile`, `reconcile-stamp` or a `.context/` write against this repo.
> Tests use `tmp_path` repos only. Precondition for Wave 3: W0's
> `context_write_lock` is committed (`grep -n "def context_write_lock" dummyindex/context/shared/atomic_io.py`).

## Wave 1 — new basis module, committed acks, gate text

- [x] Task 1: add `dummyindex/context/build/doc_basis.py` (move `blob_sha`, add `basis_sha`, `FeatureBasis`, `read_basis`, `write_basis`, `snapshot_files`, `snapshot_docs`, `drifted_paths`) with new `tests/context/build/test_doc_basis.py` — check `.venv/Scripts/python -m pytest tests/context/build/test_doc_basis.py -q`
- [x] Task 2: move the ack store to committed `.context/drift-acks.json` with a legacy read of `cache/drift-acks.json`. Add `drop_feature_acks` in `dummyindex/context/domains/drift_acks.py`, with new `tests/context/domains/test_drift_acks_committed.py` — check `.venv/Scripts/python -m pytest tests/context/domains/test_drift_acks_committed.py tests/context/domains/test_drift_acks.py -q` <!-- task:task-a4427671f35fa484 -->
- [x] Task 3: change the Stop gate text in `dummyindex/context/reconcile_gate.py` to the per-feature verify, then the stamp. Add new `tests/context/test_reconcile_gate_wording.py` — check `.venv/Scripts/python -m pytest tests/context/test_reconcile_gate_wording.py tests/context/test_reconcile_gate.py -q` <!-- task:task-b981ef02741576f6 -->

## Wave 2 — reconcile report

- [x] Task 4: in `dummyindex/context/build/reconcile.py`, add `_feature_records`, `AnchorStatus.CONTENT`, `unreadable_feature_records`, content drift, owned-only `removed_files`, and the `map/files.json` unowned scan. Add new `tests/context/build/test_reconcile_orphan_content.py` — check `.venv/Scripts/python -m pytest tests/context/build/test_reconcile_orphan_content.py tests/context/build/test_reconcile.py tests/context/build/test_index_repair.py -q` <!-- task:task-cef1feb1bab1481c -->

## Wave 3 — verify and stamp

- [x] Task 5: in `dummyindex/context/build/reconcile.py`, add `verify_feature`, `VerifyStatus` and `VerifyResult`. Make the stamp refuse on drift and never write a basis in the stamp. Write manifest → meta last, report `write_error`, and hold `context_write_lock`. Add new `tests/context/build/test_reconcile_per_feature_basis.py` and update the five named tests in `tests/context/build/test_reconcile.py` — check `.venv/Scripts/python -m pytest tests/context/build/test_reconcile_per_feature_basis.py tests/context/build/test_reconcile_orphan_content.py tests/context/build/test_reconcile.py tests/context/build/test_index_repair.py -q` <!-- task:task-ebd65ebe41e8e927 -->

## Wave 4 — consumers

- [x] Task 6: in `dummyindex/context/drift.py`, add v2 basis rows, the oldest-core-doc mtime fallback, the unreadable-records section and the new footer text. Add new `tests/context/test_drift_basis_v2.py` and update the three named tests in `tests/context/test_drift.py` — check `.venv/Scripts/python -m pytest tests/context/test_drift_basis_v2.py tests/context/test_drift.py tests/context/cli/test_plan_update_json.py tests/context/cli/test_plan_update_badge.py tests/context/test_reconcile_gate.py tests/context/test_reconcile_scope.py -q`
- [x] Task 7: add `reconcile-stamp --feature`, the refusal/write-error/lock messages and `reconcile --json` `unreadable_feature_records` in `dummyindex/context/cli/reconcile.py`. Route `maintain stamp` to the per-feature verify in `dummyindex/context/cli/maintain.py`. Use `basis_sha` and the lock in `dummyindex/context/cli/drift_ack.py`. Update `dummyindex/context/cli/help.py`. Add new `tests/context/cli/test_reconcile_stamp_feature_cli.py` and update `test_stamp_wraps_reconcile_stamp_and_ticks_units` in `tests/context/cli/test_maintain.py` — check `.venv/Scripts/python -m pytest tests/context/cli/test_reconcile_stamp_feature_cli.py tests/context/cli/test_maintain.py tests/context/build/test_reconcile.py -q` <!-- task:task-b3d7e738abd1cdc1 -->

## Wave 5 — skill text

- [x] Task 8: rewrite the reconcile procedure in `dummyindex/skills/council/65-reconcile.md` and the gate lines in `dummyindex/skills/skill.md` (ASD-STE100). Check `.venv/Scripts/python -m pytest tests/test_skills_doc_hygiene.py -q`, and `grep -n "does \*\*not\*\* block on" dummyindex/skills/council/65-reconcile.md` prints nothing <!-- task:task-be2feaf938c665e2 -->

## Wave 6 — acceptance

- [x] Task 9: run the full lane test command from `plan.md` task 9 into `D:/temp/ctxfix/laneB-acceptance.log`. The last line shows 0 failed, or only failures that `D:/temp/ctxfix/baseline-failures.txt` lists.
- [x] Acceptance: a bare `stamp_reconciled` refuses while a feature is drifted, and `meta.json` bytes do not change (`tests/context/build/test_reconcile_per_feature_basis.py` passes).
- [x] Acceptance: `verify_feature` writes `features/<id>/basis.json` v2 for one feature, and the other drifted feature stays drifted (same file passes).
- [x] Acceptance: an orphaned anchor with a basis for every feature gives status `content` and only content drift (`tests/context/build/test_reconcile_orphan_content.py` passes).
- [x] Acceptance: LF committed and CRLF in the worktree give no drift (`tests/context/build/test_doc_basis.py` passes).
- [x] Acceptance: the gate reason names `reconcile-stamp --feature` and `drift-ack`, and has no `just run` (`tests/context/test_reconcile_gate_wording.py` passes).
