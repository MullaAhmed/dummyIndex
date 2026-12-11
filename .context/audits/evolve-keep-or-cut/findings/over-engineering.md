# Over-engineering: cost of keeping the self-evolution subsystem

**Cut native and replay experiments (about 1,770 source lines, 1,050 test lines), freeze observe, probation and closeout learning, keep the small core.**
Evolve holds 8,177 of 83,141 package lines (9.8%; 8,496 with `shared/lesson` and equip's patch seam), 5,454 test lines, 289 of 5,564 test cases (5.2%) and 103.5 s of test time.
It had no commit since 2026-12-01 (102 commits repo-wide), and this repo shows almost no use: one `harvest` event and one `prepared` learning event.

## Method and limits

- Tests: `pytest tests/evolve` gave 284 passed, 5 skipped (POSIX modes, symlinks), 0 failed, 14 `legacy_shape` warnings, in 103.50 s. Full-suite run time is `unverified`.
- Churn headline (evolve proper): 18 commits, 2 `fix`, 12 `feat`, a `fix`/`feat` ratio of 0.17 against 95/139 (0.68) repo-wide. This is a union by hash over old and new paths, without `--follow`. Low churn may mean low use, not high quality.
- The `git log --follow` union over all nine components gives 23 commits, 4 `fix`, 13 `feat`. It includes `lesson` and equip's patch seam, which holds all four 2026-06 commits and 2 of the 4 `fix` commits. By month: 2026-06: 4, 2026-09: 1, 2026-11: 18, 2026-12: 0.
- History is squashed. `evolution.jsonl` has an event from 2026-08-23, but the earliest surviving evolve commit is the 2026-09-03 squash `#13`. All counts are floors.
- All nine pre-split commits on `observe/` and `probation/` are dated 2026-11-08. That one fleet run wrote them is `unverified`.
- Usage evidence covers this one repo. It is not proof that no user relies on a component.

## Cost table

| Component | Source LOC | Test LOC | Commits | `fix` | Runtime cost |
|---|---|---|---|---|---|
| 1 loop core (incl. `evidence.py`, `cli/evolve.py`) | 3,005 | 1,575 | 9 | 0 | none by itself |
| 2 native | 854 | 535 | 2 | 0 | none (on demand) |
| 3 experiments | 753 | 464 | 2 | 0 | none (on demand) |
| 4 closeout learning + `lesson` | 762 | 730 (+ part of `test_closeout.py`) | 6 | 1 | in closeouts with `transfers` or `learning_reflection` |
| 5 observe | 1,341 | 1,038 | 4 | 0 | Stop hook, every turn |
| 6 probation (incl. its CLI) | 1,543 | 1,255 | 8 | 2 | SessionStart, at most 1,600 chars |
| 7 living rules | 168 | none dedicated | 2 | 0 | none |
| 8 equip patch seam | 68 | 131 | 7 | 2 | none |
| 9 skill docs | 401 (md) | n/a | 4 | 0 | 533-byte description per session |
| **All** | 8,496 py + 401 md | 5,454 in `tests/evolve` | 23 | 4 | |

## Runtime and surface costs

- **Stop hook** (`dummyindex/context/hooks.py:L215-L226`): async, fires after every turn. `install()` writes every event body with no opt-in or filter (`hooks.py:L391-L396`, `L460-L520`), and `context upgrade` calls it (`build/context_upgrade.py:L531-L533`). It starts one `dummyindex` process and no further subprocess. `dummyindex/evolve/cli/evolve.py:L59-L93` defaults to `~/.claude/projects` and `~/.codex/sessions`. `evidence.py:L306-L317` globs this repo's Claude transcripts and `rglob`s **all** Codex sessions, within a 20 s budget (`evidence.py:L367`). It writes under `.context/cache/` and injects 0 bytes. `DUMMYINDEX_EVOLUTION=off` disables the scan but still starts the process. Latency is `unverified` (the verb writes). This repo's untracked `.claude/settings.json` has no such entry although the installed CLI defines one; the reason is `unverified`.
- **SessionStart** (`dummyindex/context/cli/memory.py:L54-L69`, `probation/render.py:L48-L117`): in-process, no subprocess. It syncs, reads items, exposures and learning events, and writes state. The block is at most 1,600 characters (about 400 tokens), and empty when there is no live item and no pending action.
- **Installer**: installs the `dummyindex-evolve` skill (4 files, 23,138 bytes) and the Stop hook. Its 533-byte description enters every session's skill list (about 130 tokens).
- **CLI**: 13 `evolve` verbs, with 3 more sub-verbs under `probation`.
- **Docs**: 401 skill lines. `docs/` has 54 matching lines in 9 files, 36 of them in `docs/reference/01-conventions.md`. `build/SKILL.md:L180` and `gc/SKILL.md:L78` tell agents to process a learning event. The `audit`, `plan` and `council/15-conventions.md` skills do not mention evolve. `equip` and `update` use "evolve" for the patch seam. `.context/features/{observe,probation,lesson}` add 357 lines.

## Findings (largest first)

- `dummyindex/evolve/evolve_native.py:L1-L621` — high — `delete:` The native experiment protocol costs 854 source, 535 test and 118 doc lines for a path with no observed use. — The total includes `evolve_native_response.py` (80) and `evolve_native_snapshot.py` (153). One lazy production caller (`evolve_experiments.py:L372-L374`); 2 commits; no `.context/gc/guidance-utility.json` here. — `status: open`
- `dummyindex/evolve/evolve_experiments.py:L1-L753` — high — `delete:` Paired replay is a second qualification system beside the pytest gate. — Callers: `cli/evolve.py:L169-L260` and native only; `promote` does not need it. 753 source, 464 test, 81 doc lines. The external-executor path ships no runner: the user must write one (`skills/evolve/replay-protocol.md:L12-L19`). — `status: open`
- `dummyindex/context/hooks.py:L215-L226` — medium — `yagni:` Every hook install adds a per-turn transcript scan before the user has opted into evolution. — Consumers are probation and `harvest`; no ledger exists here. An opt-in costs about 12 lines. — `status: open`
- `dummyindex/evolve/probation/actions.py:L1-L371` — medium — `yagni:` The probation state machine has no observed item and every threshold is marked "uncalibrated default". — Package 1,390 lines plus 153 CLI; 10 thresholds (`probation/constants.py:L1-L12`); no `.context/cache/evolution/probation` here. It is entangled with learning (`evolve_learning.py:L245`, `L359`; `probation/sync.py:L14`). — `status: open`
- `dummyindex/evolve/cli/evolve.py:L549-L880` — low — `shrink:` `apply`, `promote`, `rollback` and `discard` repeat the same parse, index, context and run-dir preamble. — 4 copies; one helper saves about 90 lines. Hand-rolled flag parsing itself is repo convention (`context/cli/audit.py:L261`), so there is no `stdlib:` finding. — `status: open`
- `dummyindex/evolve/evidence.py:L467-L536` — low — `delete:` `expose_case` becomes dead if the two high findings are applied. — Callers: `evolve_experiments.py:L553`, `evolve_native.py:L148`, tests. About 70 lines. — `status: open`
- `dummyindex/evolve/evolve.py:L778-L826` — low — `delete:` `load_candidates` has no production caller. — Only `__all__` and `tests/evolve/test_evolve.py:L227-L237`; the CLI has its own `_load_candidate_lines` (`cli/evolve.py:L324-L340`). 49 lines. — `status: open`
- `dummyindex/evolve/evolve.py:L77-L87` — low — `delete:` Five constants and `_section_date` (`L262-L269`) have no reference anywhere. — 0 callers; 19 lines. — `status: open`
- `dummyindex/evolve/evolve_learning.py:L101-L106` — low — `yagni:` `enqueue_learning` accepts `lesson`, `expected_sha256`, `replacement` and `verified`, which no production caller passes or reads back. — Callers `evolve_learning.py:L431` and `probation/sync.py:L232`; about 8 lines. They feed the identity hash, so removal changes IDs of stored events. — `status: open`
- `dummyindex/evolve/evolve.py:L1-L908` — info — `shrink:` Four files exceed the repo's 600-line split rule. — `evolve.py` 908, `cli/evolve.py` 880, `evolve_experiments.py` 753, `evolve_native.py` 621 (`.context/conventions/coding-practices.md:L74`). This raises review cost and saves no lines by itself. — `status: open`

## Verdicts

| Component | Verdict | Reason | Evidence that would flip it |
|---|---|---|---|
| 1 loop core | keep | Gate, promotion and rollback underpin learning and probation; 0 `fix` commits. | No `promote` event in user repos after a set period → freeze. |
| 2 native | cut | 854 + 535 lines, severable at one import. | Recorded native experiment receipts from real runs. |
| 3 experiments | cut | Second qualifier with no shipped executor. | A real user runner, or utility rows that changed a promotion. |
| 4 closeout learning | freeze | Wired into closeout; `lesson` also serves `equip/lifecycle/library.py:L19` and `proposals/closeout.py:L12`. | `applied` learning events → keep. Only `prepared` or `NO_ENTRY` → cut the learning half, not `lesson`. |
| 5 observe | freeze | Only per-turn cost, so also make its hook opt-in; `evidence.py` and probation depend on it, so a cut means a rewrite. | Attributed corrections that led to rules → keep. None → cut with 6. |
| 6 probation | freeze | Newest `fix`-bearing code with no observed item. | One item promoted by evidence → keep. None → cut with 5. |
| 7 living rules | keep | 168 lines, used by core, learning, probation and experiments. | All of 4 and 6 cut. |
| 8 equip patch seam | keep | Not part of the loop: no evolve import; caller `context/cli/equip/verbs.py:L311`. | `equip patch` removed. |
| 9 skill | keep | Shrink: drop `native-protocol.md` and `replay-protocol.md` (199 lines) with 2 and 3. | 2 and 3 are retained. |

## Scope of the net figure

The figure counts source Python only: native 854, experiments 753, CLI verbs `utility` and `experiment` 92, `expose_case` 70, and dead code 76. It excludes about 1,050 test lines, 199 skill-doc lines and the optional preamble helper. `tests/test_import_boundaries.py:L29-L36` also needs the removed module names dropped. `dummyindex/evolve/` imports only the standard library, so no dependency can be removed. Cutting 5 and 6 later would remove about 2,900 more lines but needs a rewrite of `evidence.py`; that is not counted.

net: -1845 lines, -0 deps possible.
