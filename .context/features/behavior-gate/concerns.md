## Correctness of the instrument

- **The grader is a regex heuristic, and its ceiling is real.** It reliably detects a rule being *dropped*. It detects a rule being *contradicted* only for a named set of inversions (`tests/eval/behavior_gate.py:177-185`, `tests/eval/behavior_gate.py:327-335`). The trim of the module docstring removed the note that says so (`tests/eval/behavior_gate.py:1-8`). Restore it, and do not claim wider coverage.
- **Per-check rates carry noise.** One known misread is a past-tense statement read as a next action. The test pins it (`tests/eval/test_behavior_gate.py:195-203`). Treat a rate as a signal with a few points of error, not a measurement.
- **`action_first` is lead-only by design.** A reply whose first line names a real path but is otherwise pure hedging passes (`tests/eval/behavior_gate.py:185-210`). A small control-arm leak is expected and is not noise.
- **`_is_single_bounded_action` has an escape hatch.** A terse multi-step reply built from verbs outside `_ACTION_VERBS` can pass `numbered_steps` vacuously (`tests/eval/behavior_gate.py:257-272`). A coordinated-list guard mitigates this (`tests/eval/behavior_gate.py:244-254`). The verb list is closed, so a sufficiently plain reply can still slip.

## Cost and flakiness

- **The arms test spends real tokens on the user's account.** A sweep takes about 11 minutes at 3 probes × 2 arms × 3 repeats (`tests/eval/test_behavior_arms.py:35-42`, `tests/eval/BEHAVIOR_BASELINE.md:12-26`). The test skips at *collection* time, before `behavior_arms` is imported (`tests/eval/test_behavior_arms.py:16-26`). So a default `pytest -q` cannot shell out.
- **A CLI timeout is a harness failure, not a signal.** `_DEFAULT_TIMEOUT_S` is 600 seconds because a 180-second ceiling aborted a real sweep (`tests/eval/behavior_arms.py:47-50`). A missing CLI, a timeout, a non-zero exit, and empty output all raise `BehaviorArmError` (`tests/eval/behavior_arms.py:108-150`).
- **The gate is model-version-sensitive.** Both arms run whatever `claude` resolves to. A model update moves both rates. The recorded numbers are pinned to a date and a transport, not to a model id (`tests/eval/BEHAVIOR_BASELINE.md:12-26`).

## Discipline

- **Never retune a threshold to fit an observed result.** The recorded run misses its floor, 0.56 against 0.60 (`tests/eval/behavior_arms.py:246-247`, `tests/eval/BEHAVIOR_BASELINE.md:54-65`). The floor was left alone. A green gate bought by moving the bar would be worse than no gate.
- **Discarded measurements stay written down.** `BEHAVIOR_BASELINE.md` keeps the confounded first run (`tests/eval/BEHAVIOR_BASELINE.md:85-100`). It shows a plausible-looking harness inverting its own result.

## Coupling

- **One source of truth for the policy.** `ALWAYS_ON_OUTPUT_POLICY` is imported, never copied (`tests/eval/behavior_arms.py:17`). A literal in its place would test a stale copy. The rule-copy canary guards the same failure on the docs side.
- **The grader lives under `tests/`.** It is test-support code, importable as `tests.eval.behavior_gate`. Nothing in `dummyindex/` may depend on it.
