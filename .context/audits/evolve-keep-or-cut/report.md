# Audit report: keep, freeze or cut the self-evolving subsystem

Slug `evolve-keep-or-cut`. Date 2026-12-11. Mode `standard`. Auditors ran on Sonnet 5.5. The conductor wrote this report and gave the ruling.

## Executive summary

- **Ruling: it is not worth keeping. Cut all of `dummyindex/evolve/`** (8,177 Python lines, 9.8% of the package, plus 401 skill lines and 5,454 test lines).
- The subsystem has no adopted output: 0 promoted rules, 0 managed rule blocks, 0 measured gains. All six auditors confirmed this, and the keep advocate conceded it.
- External evidence shows gains in two cases: systems with a scored held-out task set, and lessons from verified repairs that an owner approves. This repo has no such task set, and an earlier decision left that evaluation out of scope. The second case needs no loop code.
- Keep three things: the `equip patch` seam, the `context/shared/lesson` validator, and the closeout-lesson habit as skill text with user approval (no code).
- One dispute remains. The keep advocate asks for a 7-week review-only trial of closeout learning. The advocate expects the trial to fail.

## Ruling for each component

| # | Component | Python lines | Ruling | Auditor votes (cut / freeze / keep) | Evidence that would change the ruling |
|---|---|---|---|---|---|
| 1 | Loop core (`evolve.py`, `evolve_gate.py`, `evolve_promotion.py`, `evidence.py`, `cli/evolve.py`) | 3,005 | cut | 1 / 3 / 2 | A scored held-out task set is wired in and shows one gain |
| 2 | Native (`evolve_native*.py`) | 854 | cut | 6 / 0 / 0 | A real native run with a held-out gain |
| 3 | Experiments (`evolve_experiments.py`) | 753 | cut | 6 / 0 / 0 | A real consumer of `utility` or `experiment` results |
| 4 | Closeout learning (`evolve_learning.py`) | 511 | cut, replace with skill text | 1 / 2 / 3 | Users who have `applied` events that they kept |
| 5 | Observe (`observe/`) and the Stop hook | 1,341 | cut | 5 / 1 / 0 | At least 50% genuine corrections and 1 adopted rule |
| 6 | Probation (`probation/`, `cli/evolve_probation.py`) | 1,543 | cut | 5 / 1 / 0 | 1 genuine item that is later promoted |
| 7 | Living rules (`living_rules.py`) | 168 | cut, keep the idea | 1 / 2 / 3 | A managed rule block that is caught stale, with no false alarm |
| 8 | Equip patch seam (`context/domains/equip/lifecycle/evolve.py`) | 68 | keep | 0 / 0 / 6 | No `equip patch` call in 90 days |
| 9 | Skill `dummyindex-evolve` | 401 (md) | cut | 2 / 2 / 2 | Any core component stays, then trim the skill |

The Nightwing freeze votes on components 5 and 6 depended on one premise: that a cut needs a rewrite of `evidence.py`. Round 1 refuted that premise. `evidence.py` can be deleted whole.

**On components 1, 4, 7 and 9 the ruling goes against the larger group of votes.** Most keep and freeze votes there came from a single lens. The `architecture` votes state "coupling view only; user value is not assessed". The `over-engineering` keep votes rest on "learning and probation depend on it". When components 4, 5 and 6 go, that reason goes too. The section "Unresolved disagreement" gives the reasons for the ruling.

## Panel and rounds

| Round | Auditor | Lens | File |
|---|---|---|---|
| 0 | `realized-value` (Batgirl) | Did it produce value? | `findings/realized-value.md` |
| 0 | `over-engineering` (Nightwing) | Carrying cost. The only auditor that ran tests. | `findings/over-engineering.md` |
| 0 | `architecture` (Zatanna) | Coupling and removal blast radius | `findings/architecture.md` |
| 0 | `landscape` (Raven) | Comparison with external meta-harnesses and self-evolving harnesses | `findings/landscape.md` |
| 1 | `keep-advocate` (Hawkgirl) | Strongest case to keep | `findings/keep-advocate.md` |
| 1 | `cut-prosecutor` (Catwoman) | Strongest case to cut | `findings/cut-prosecutor.md` |

The audit ran 2 rounds. Round 1 changed the status of findings. The advocate and the prosecutor agree on 5 of 9 components (2, 3, 5, 6, 8) and disagree on 4 (1, 4, 7, 9). No further round ran, because the remaining dispute is a value judgment, not a fact.

The conductor read these source lines again before the ruling: `evolve_learning.py:L166`, `L196-L208`, `L396-L399`; `evolve_gate.py:L61-L63`, `L396-L407`; `evolve/cli/evolve.py:L19`; `context/cli/__init__.py:L95-L106`; `context/hooks.py:L215-L226`. All match the findings that cite them.

## Confirmed findings

### High

1. **No adopted output.** `.context/gc/evolution.jsonl:L1` holds 1 event, a `harvest` from 2026-08-23. There is no `gate`, `promote`, `rollback` or `discard` event. `git log -G'dummyindex:rule' -- .context/conventions` finds no rule block. The squash at `376e06d` does not hide a promotion: the ledger is append-only and has 1 line at that commit.
2. **The gate cannot reject a wrong convention rule.** `evolve_gate.py:L396-L407` gives `pass` when the candidate test run passes. The selected tests need not read the target file. The gate itself records "model behavior improvement unmeasured" (`evolve_gate.py:L61-L63`). Scope is disputed for skill-text targets: see Disputed findings.
3. **Closeout learning applies a model-written rule with no approval.** `evolve_learning.py:L396-L399` calls `promote_files` on a `pass`. The model also declares `verified: true` (`L205`) and names the tests.
4. **The correction detector records agent text as human corrections.** `observe/importer.py:L25-L62` and `L262-L281` use a keyword filter on any user row. In a second local repo, 81 of 82 stored corrections are pasted text, and 76 are sub-agent reports. A filter on pasted blocks (about 1 line) leaves 1 correction in 24 days. That supply is too thin to run probation.
5. **The probation nudge is injected and not acted on.** 399 SessionStart nudges, 0 `evolve attribute` calls, 0 attributions, 0 probation items. The counts are confirmed. The cause is disputed: see Disputed findings.
6. **Removal has three traps.**
   - Nothing deletes installed `dummyindex-evolve` skill folders (`dummyindex/skills/__init__.py:L5-L15`, `uninstall.py:L131,L160`).
   - If the package is deleted but `_closeout_learning` stays, every closeout exits 1 (`context/cli/__init__.py:L95-L106`).
   - 7 test files outside `tests/evolve` import evolve at module level (3,175 lines) and fail collection.

### Medium

7. **The only candidate is stranded, and the queue hides it.** Rule `tree-node-stub-contract` has state `prepared` since 2026-11-08. `pending_learning` returns only `state == "pending"` (`evolve_learning.py:L166`), so `learning --next` never offers it again.
8. **The manual loop stopped after step one.** 220 harvested items produced 0 diagnoses in 16 weeks. Nothing starts the loop.
9. **Native execution and experiments never ran.** 1 experiment spec exists and was not run. Replay needs user-written cases, and no runner ships.
10. **The Stop observer is opt-out.** `context/hooks.py:L215-L226` installs an async per-turn transcript scan with no opt-in. This repo does not install its own observer.
11. **Probation reads silence as safety.** All 10 thresholds in `probation/constants.py:L1-L12` are marked uncalibrated. At 10 clean sessions the stated 95% harm bound is still about 26%.
12. **An older installed `build` or `gc` skill can still call `evolve learning --next` after the cut.** A tombstone `evolve` verb for one release (about 8 lines) prevents an error.
13. **Under a slim cut only: queued `chat:` events can reach committed conventions** when probation is removed (`evolve_learning.py:L243-L257`, `L356-L385`). A full cut removes this path.
14. **Closeout learning pulls in all of observe for a 4-line `digest` function** (`evolve_learning.py:L20`, `evidence.py:L39`).
15. **After a cut, `learning_reflection` is validated and then dropped** (`proposals/closeout.py:L154-L162`). Four skill documents still tell agents to send it.
16. **The boundary test hard-codes the evolve wiring** (`tests/test_import_boundaries.py:L103-L108`).

### Low and info

17. Dead code in the kept path: `load_candidates` (49 lines), five constants and `_section_date` (19 lines), four unused `enqueue_learning` parameters.
18. Four files exceed the 600-line split rule: 908, 880, 753 and 621 lines.
19. The kill switch `DUMMYINDEX_EVOLUTION=off` covers only part of the subsystem. It is not a freeze.
20. A stale global Stop hook stays until the next global hook install. It is harmless (`|| true`, `exit 0`).
21. The equip "evolve" file is the `equip patch` verb. It imports nothing from `dummyindex.evolve` and has real use. Keep it.
22. `context/shared/lesson` (251 lines), `EvolveError` and `project_lock` serve closeout, gc and the build loop. They must stay and must not be renamed.

## Findings from one auditor only (not confirmed by a second)

- **Hazard, code read, not executed.** `evolve apply` plus `evolve promote` on run `learning-0b8ce7d2c87d70a7833d` can write an old copy of `.context/conventions/data-access.md` over the current file if the tests pass. The staged file is a whole-document copy from before later edits. **Do not promote that run.** (cut-prosecutor N1)
- A CRLF checkout (`core.autocrlf=true`, confirmed) changes the hash of the evidence receipt, so that event cannot be resumed here. (cut-prosecutor N2)
- 340 of 397 nudged transcript files are sub-agent sessions. (keep-advocate)

## Disputed findings

| Finding | One side | Other side |
|---|---|---|
| Gate cannot reject a wrong edit (landscape F1) | True for any guidance edit | True for conventions. Skill-text targets have structural tests that can reject a bad edit, but not judge behavior |
| Nudge is ignored (realized-value F4) | Hosts ignore it | Most nudges went to sub-agents, and the nudge has no instruction |
| Correction capture duplicates host memory (landscape F7) | Auto memory already records corrections | True for probation. Committed closeout rules are shared; host memory is machine-local |
| No support for more automation (landscape F9) | Matched-budget retry beats automatic harness evolution | The cited study covers autonomous search, not approved lessons |
| Source-hash staleness is distinctive (landscape F10) | No host tool has it | It has no caller outside evolve, 0 rule blocks, hashes whole files, and gives a false stale on CRLF |

## Refuted

- "A cut of observe needs a rewrite of `evidence.py`" (over-engineering scope note). `evidence.py` can be deleted whole.
- "`verified: false` shows the candidate failed verification" (realized-value F5 detail). That field is an unused default.
- "The squash or the 30-day transcript limit can explain zero promotions." The committed ledger and the rule blocks do not depend on either.

## External comparison

Raven compared this design with 26 systems. The full table is in `findings/landscape.md`.

- **What works elsewhere:** gated evolution with a scored task set and a held-out set (GEPA, SkillOpt), and curated skills. Lessons from verified repairs that an owner or evaluator approves also gave gains (S-Code, +10.6 and +12.0 points over no memory; author-reported preprint of 2026-12-04). That is the pattern this ruling keeps as skill text. Most gain figures are author-reported.
- **What does not:** self-written guidance without outcome feedback scores below no guidance (−8.1 to −11.5 points). LLM-written context files changed success by −0.5% and −2% and raised cost 20–23%. Automatic harness evolution lost to matched-budget retry on Terminal-Bench 2.1 (69.7 against 82.0) and gained +0.0 on disjoint tasks.
- **This design against that evidence:** it evolves prose only, its default gate does not score behavior, and it ships no task set. No reviewed system promotes a rule because no correction was seen.
- **Preconditions this project does not have:** an automatic scorer, a task set with search, selection and held-out splits, and volume. Raven's own estimate is about 600 paired tasks to detect a 5-point gain.
- **Overlap:** Claude Code auto memory is on by default and records corrections. It covers the observe and probation path.
- **Substitutes:** SkillOpt-Sleep for the full loop (preview, MIT; no published gain was found). claude-reflect for correction to `CLAUDE.md` with user approval. `claude plugin eval` for skill evaluation. None of them gives source-hash staleness.

Two auditors checked 5 distinct sources against the original pages (arXiv 2602.12670, 2602.11988, 2607.12227, 2608.02636, 2612.07455). All 6 checks match. Two caveats apply: in 2602.12670 the agent wrote skills before it solved the task, which is weaker evidence against lessons written after an outcome; in 2602.11988 developer-written files beat LLM-written files (p=0.038). The conductor did not reproduce any external result.

## Unresolved disagreement: closeout learning

**Keep advocate.** Keep closeout learning, made review-only, on a trial. Retain about 2,300 Python lines. Pass needs at least 3 applied rules from 3 closeouts by 2027-01-31, then 2 of 3 repro cases must go from at most 1 pass in 5 to 5 in 5. A fail means a full cut. The advocate states: "On base rates I expect the trial to fail."

**Cut prosecutor.** Cut the code. Yield is 1 event from 9 closeout receipts and 0 applied. The approval step that a review-only version adds is what `git diff` already gives. Replace it with skill text: if a closeout verified a lesson, show the user the convention diff and ask.

**Ruling: cut.** Reasons:

1. No auditor showed value in any retained part. Its own advocate expects the trial to fail.
2. The retained code adds three things over skill text: a pytest run that cannot judge a rule, exact-bytes apply and rollback that git already gives, and a staleness check that nothing calls.
3. The slim option costs at least as much as the full cut (static estimates from one auditor: 1.5–2.5 days against 1.5–2 days), plus five fixes: review-only, re-offer of `prepared` events, the `chat:` guard, the `evolve/cli/evolve.py:L19` import, and the stranded-run hazard.
4. Every deletion in the slim option is also in the full cut, so the full cut wastes no work.
5. The full cut is reversible with `git revert`.

The trial is the valid alternative if the owner wants one more test. It is a decision for the owner.

## What the cut contains

Static estimates from `architecture` and `cut-prosecutor`. No test ran for them.

- **Delete:** `dummyindex/evolve/` (8,177 lines), `dummyindex/skills/evolve/` (401 lines), `tests/evolve/` (5,454 lines), `tests/context/cli/test_closeout_exit_codes.py` (160 lines, after its non-learning cases move).
- **Keep:** `context/domains/equip/lifecycle/evolve.py`, `context/shared/lesson` validator, `EvolveError`, `project_lock`, acceptance of the `learning_reflection` manifest key, committed `.context/gc/` history.
- **Order:** (1) retired-skill list and tombstone verb; (2) unwire `context/cli/__init__.py` and the Stop hook; (3) delete package, skill and tests; (4) edit skill documents and docs; (5) run the full suite.
- **Needs owner approval:** deletion of the stranded run `.context/gc/evolve/learning-0b8ce7d2c87d70a7833d/` and its event.
- **Keep as an idea:** source-hash staleness for rules, written into reconcile later with newline normalization.
- **Effort:** 1.5–2 days. **Suite cost removed:** 289 of 5,564 test cases and 103.5 s.

An audit does not change source. Use the plan and build workflow to implement the cut.

## Limits

- Usage evidence covers one machine, one developer and about 30 days of transcripts. Other users of the package are unverified. The public repository has 9 stars and 0 forks, and no issue mentions `evolve`.
- Codex transcripts were not scanned.
- Line and effort figures for the cut are static estimates.
- External figures come from abstracts and extracted paper text. Several sources are recent preprints.
- Another session changed `buildloop/` and `gc/` files and added commit `206eba3` during this audit. All 50 in-scope files kept their start hashes through round 1.

## Lesson

No lesson was submitted. A keep-or-cut ruling is not a convention rule, and a submission would send the result through the mechanism under audit.
