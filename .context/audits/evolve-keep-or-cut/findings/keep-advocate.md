# Keep-side defence (round 1): evolve-keep-or-cut

**Strongest claim.** One narrow path deserves a time-boxed trial: closeout learning, made review-only. The low use of it is confounded by an auto-apply design, a rarely met trigger and a stranding defect, and committed convention rules are something machine-local host memory does not give.
**Largest concession.** Cut native, experiments, observe, evidence and probation now. I cannot show that any component has produced value: 0 promotions, 0 managed rules, 0 measured gain. On base rates I expect the trial to fail.

Anchors below are `path:line` in this checkout. "Repo B" is the second local repo, as in `realized-value.md`.

## What is wrong or weak in the case for cutting

1. **Sample.** The usage data is one machine, one developer and about 30 days of transcripts. It says nothing about other users of the package (`unverified`).
2. **F2 is a small defect, not unfixable noise.** I replayed the 82 stored corrections. 81 open with the host's `<pasted_content` wrapper. Stripping pasted blocks in the prefilter (`dummyindex/evolve/observe/importer.py:44`, about 1 line) leaves **1 of 82**, and that one is the clear human correction. Limits: this is in-sample, on one host. It does not give a precision rate (n=1). A correction that a human pastes would be missed.
3. **The nudge audience was mostly sub-agents.** The nudge appears in 397 transcript files: 340 are sub-agent sessions with their own brief, 11 are other dummyPlane sessions and 46 open with a plain prompt. The 46 plain sessions also did not act. The `Next:` line carries no instruction or protocol pointer, under a header that lists zero rules (`probation/render.py:L31-L38`, `L142`).
4. **The one candidate is stranded by a defect.** `pending_learning` returns only `state == "pending"` (`evolve_learning.py:L166`). `learning_status` reports `prepared` as `pending` (`L58`). So `learning --next` (`cli/evolve.py:L119`) and the SessionStart line (`probation/render.py:L143`) never offer a `prepared` event again. Why the gate did not run the first time is `unverified`.
5. **Limit of points 2 to 4.** A fixable defect shows that disuse proves little. It does not show value. After the detector fix, Repo B's ledger holds 1 correction between 2026-11-16 and 2026-12-09. Probation needs 10 exposed sessions over 3 days (`probation/constants.py:L5-L6`) and still has 0 attributions. The supply is too thin to run it.

## D1. Closeout learning: keep, review-only

- **Concede:** auto-apply is not defensible. `evolve_learning.py:L396-L399` promotes on a project-test pass. The gate cannot judge a convention rule.
- **Auto-apply is a drift from the first design.** The first spec made `promote` its own step (`self-improvement-loop/spec.md:L46-L47`). The probation spec named auto-apply as a problem for chat rules and kept it for closeout (`evolution-probation-lifecycle/spec.md:L5-L7`, decision 3 at `L126`).
- **Fix:** delete the promote branch (`L396-L415`, about 20 lines). A passing event stays `evaluated` and the user runs `evolve promote`. Update the tests that assert auto-apply. I did not run `promote` on a learning run end to end (`unverified`).
- **Why keep it.** It is the only evolve path that spine commands call (`context/cli/__init__.py:L95-L106`, `build/SKILL.md:L181`). Its output is a committed rule that the team and both hosts read. Auto memory is machine-local (per `landscape.md` §3).
- **External support:** approval-gated lessons from verified repairs raised success by 10.6 and 12.0 points over no memory (arXiv 2612.07455; author-reported, 7 days old). Their trigger is stronger than ours: a failing check that then passes. Ours is a self-declared `verified: true` (`evolve_learning.py:L205`).

## D2. Loop core: freeze, trimmed; cut with D1 if the trial fails

- **Concede F1 for conventions.** A pass needs only a passing candidate arm (`evolve_gate.py:L396-L407`), and tests need not read the target (`L165-L175`).
- **Dispute F1 as "any guidance edit".** For packaged skill targets the suite has structural assertions on skill text (4 files with 54, 16, 13 and 15 test functions: doc hygiene, CLI doc sync, doc ratchet, check budget). Those can reject a bad edit. They cannot judge behaviour.
- **Concede the manual loop.** `harvest` ran once on 2026-08-23. It has had 0 diagnoses since. No hook or lifecycle skill starts it. Cut `harvest`, `diagnose`, `apply`, `check_predictions`, `evidence`, `utility` and `experiment`.
- **Why freeze the rest and not cut it today.** Closeout learning needs `record_event`, `validate_candidate`, the gate and the promoter (`evolve_learning.py:L20-L23`). It has no runtime cost of its own. `over-engineering.md` counts 0 `fix` commits on it. Removal stays cheap later (3 lazy imports), and every deletion in option C is also part of option A.
- **Not designed, `unverified`:** a thin proposer (lesson validation, `plan_rule`, show the diff) could replace the gate, promoter and CLI and leave under 1,000 lines. If the trial passes, do that rewrite before any new feature.

## D3. Observe and probation: cut now

- I concede both. The only consumers of observe are probation and `harvest`. With those gone it is dead code.
- Probation reads silence as safety, and the supply is about 1 genuine correction in 24 days (point 5).
- The detector fix is not worth shipping if observe goes. Note: the memory miner uses the same `human_prompt_text` filter (`memory/miner/scan.py:L260`), which survives. Whether pasted agent output harms it is `unverified`.
- One thing is lost: exposure rows are the only record of which `.context/` docs sessions read. Nothing consumes that today, so it does not justify the code.

## D4. Living rules: keep only with D1

- All callers of `rule_status` are in evolve: `cli/evolve.py:L162`, `evolve.py:L517`, `evolve_experiments.py:L319`. The only writer of blocks is `plan_rule`. Without closeout learning there is no producer and no consumer.
- **Concede:** the staleness check has no standalone value today.
- With D1 kept, surface stale rules in `context check` (about 10 lines, estimate). Today they show only if someone runs `evolve rules`, and no one did.

## D5. Skill `dummyindex-evolve`: freeze, trimmed

- Keep `SKILL.md` (157 lines), cut to the learning, promote and rollback steps, and shorten the description that mentions harvest and overnight runs.
- Delete the native, replay and probation protocols (244 lines).
- If the trial fails, delete the skill and edit `build/SKILL.md:L181` and `gc/SKILL.md:L78`.

## D6. Why zero use

| Part | "Too new"? | Design or wiring cause |
|---|---|---|
| observe, probation | Partly: 33 days since 2026-11-08 | 81/82 pasted-text hits; nudge sent mostly to sub-agents; no instruction in the nudge |
| closeout learning | Partly: 33 days | 9 closeout receipts, 0 with transfers, 1 event; that event stranded at `prepared` |
| manual loop | **No**: about 110 days since the first harvest | Many manual steps; nothing starts it |
| native, experiments | No | Needs hand-written cases; no runner shipped for replay (per `over-engineering.md`) |

I concede two excuses. The squash cannot hide a promotion here, because `evolution.jsonl` is a committed append-only file and its content survives a squash. The 30-day transcript limit affects call counts only, not ledger entries or rule blocks.

## Payback plan

**What must be true:** closeouts produce rules that the owner accepts, and an accepted rule changes behaviour on the failure it came from.

**Step 0, now.** Run architecture option C. It is a prefix of option A, so little work is wasted. Add: review-only learning; offer `prepared` events again; make the closeout step always ask for a `learning_reflection` or `NO_ENTRY`. Estimate: 2 to 3 days (option C is 1.5 to 2.5 days; option A is 1.5 to 2).

**Step 1, operational, deadline 2027-01-31 (7 weeks).** No new evolve code.
- Base rate: 9 receipts in about 5 weeks gives about 14 more closeouts by the deadline. Applied so far: 0.
- Pass: at least 3 rules from 3 separate closeouts are `applied` by the owner and still present, and at least half of all proposals are accepted.
- Fail: run option A. No extension.

**Step 2, behavioural, only after a pass, 2 weeks.**
- 3 cases, one per applied rule, each a repro of its source incident, written by the developer (about half a day each).
- 5 runs without the rule and 5 with it per case: 30 runs.
- A case with a baseline of 2/5 or more has too little headroom for this sample and does not pass.
- Pass: at least 2 of 3 cases go from at most 1/5 to 5/5 (Fisher two-sided p ≈ 0.048 per case, with no multiple-test correction). No case gets worse by 2 or more.
- Fail: run option A.

This is a credible kill test, not a likely win. It measures large effects only. If the owner will not review proposals or write 3 cases, run option A today.

## Minimum retained set (during the trial)

| File | Lines now | Edit needed to stay importable | Reason to keep |
|---|---|---|---|
| `evolve_learning.py` | 511 | Remove promote branch and `chat:` branches (add an `ignored` guard); move `digest` in | D1 |
| `living_rules.py` | 168 | none | Only writer of rule blocks; staleness check |
| `evolve.py` | 908 | Remove harvest, predictions and their models (about 410) | `record_event`, `validate_candidate`, run names |
| `evolve_gate.py` | 543 | none | Learning calls `run_gate`, `check_receipt` |
| `evolve_promotion.py` | 138 | none | Exact-bytes apply and rollback |
| `cli/evolve.py` | 880 | Keep `learning`, `promote`, `rollback`, `discard`, `rules` (drop about 420) | Human approval step |
| two `__init__.py` | 2 | none | Packaging |

Total: 3,150 lines today, about 2,300 after the edits (estimate). Also keep `context/shared/lesson` (251) and equip's `lifecycle/evolve.py` (68), which survive every option, and a trimmed `SKILL.md`.

## Components I give up

`evolve_native*.py` (854), `evolve_experiments.py` (753), `observe/`, `evidence.py` (536), `probation/`, `cli/evolve_probation.py`, the Stop observer hook, 3 protocol docs (244 lines), and the manual harvest-to-apply loop.

## Status of other auditors' findings

`confirmed` = I re-read the source. `confirmed*` = I concur and did **not** re-check it.

| Finding | Stance | Status | Basis |
|---|---|---|---|
| realized-value F1 | concede | confirmed | 1 ledger line; `git log -G'dummyindex:rule'` is empty |
| realized-value F2 | concede, add fix | confirmed | 81/82 pasted; about 1-line fix |
| realized-value F3 | concur, lower risk | confirmed | `sync.py` `_seed`; the chat path never writes a committed rule (`evolve_learning.py:L357-L379`) |
| realized-value F4 | dispute cause | confirmed (counts), disputed (what it shows) | 0 attributions; 340 of 397 files are sub-agents. 399 not recounted |
| realized-value F5 | dispute one detail | confirmed (stranded), refuted (`verified: false` as a signal) | That field is the unused enqueue default (`L105`, `L136`); `prepared` requires reflection `verified: true` (`L205`) |
| realized-value F6 | concede | confirmed | run folder holds only `harvest.json` |
| realized-value F7 | concede | confirmed* | |
| realized-value F8 | concur, dispute last sentence | confirmed (unmeasured), disputed (1.00 argument) | 1.00 measured skill-trigger descriptions, not convention rules (`meta-harness-alignment/decisions.md` §b) |
| realized-value F9 | concur | confirmed | no `evolve` in `.claude/settings.json`; no cache dir |
| realized-value F10 | concur | confirmed* | |
| over-engineering `evolve_native.py` | concede | confirmed | 854 lines |
| over-engineering `evolve_experiments.py` | concede | confirmed | 753 lines |
| over-engineering `hooks.py:L215-L226` | concede | confirmed* | |
| over-engineering `probation/actions.py` | concede | confirmed | constants all "uncalibrated" |
| over-engineering `cli/evolve.py:L549-L880` | concur | confirmed* | |
| over-engineering `evidence.py:L467-L536` | concur | confirmed* | |
| over-engineering `load_candidates` | concur | confirmed | tests only |
| over-engineering constants, `_section_date` | concur | confirmed* | |
| over-engineering `enqueue_learning` params | concur | confirmed | no production caller passes the 4 |
| over-engineering files over 600 lines | concur | confirmed | `wc` |
| architecture `skills/__init__.py` orphan | concur | confirmed* | |
| architecture `_closeout_learning` | concur | confirmed | broad `except` at `cli/__init__.py:L95-L106` |
| architecture 7 test files | concur | confirmed* | |
| architecture boundary test | concur | confirmed* | |
| architecture `learning_reflection` dropped | concur | confirmed* | |
| architecture `shared/lesson` survives | concur | confirmed* | |
| architecture queued chat promotion | concur | confirmed | `L243-L257`, `L357-L379` |
| architecture `digest` pulls observe | concur | confirmed | `L20`, `evidence.py:L39` |
| architecture experiments leaf | concur | confirmed* | |
| architecture equip seam separate | concur | confirmed* | |
| architecture global Stop hook | concur | confirmed* | |
| architecture migration seam | concur | confirmed* | |
| architecture kill switch partial | concur | confirmed* | |
| architecture realized activity | concede | confirmed | |
| landscape F1 | concur for conventions | disputed (scope) | skill targets have structural tests, D2 |
| landscape F2 | concede | confirmed | `L396-L399` |
| landscape F3 | concede | confirmed | |
| landscape F4 | concede | confirmed* | |
| landscape F5 | concede | confirmed | |
| landscape F6 | concede | confirmed* | |
| landscape F7 | dispute for closeout rules | disputed | holds for probation (local); committed rules are shared |
| landscape F8 | no defence | confirmed* | tool page not opened |
| landscape F9 | dispute breadth | disputed | covers autonomous search, not approved lessons; see checks 1 and 2 |
| landscape F10 | concur | confirmed | `living_rules.py:L139-L168`; no value without a writer |
| landscape F11 | concur | confirmed* | |

## External citation checks

1. https://arxiv.org/abs/2607.12227 — landscape: 69.7 against 82.0 pass@1 with tests; +0.0 on disjoint tasks. Found: Table 2 and Table 3 give both. **matches.** Context: at pass@5 the gap is 79.0 against 82.0. The subject is automatic harness search, and the abstract reports gains in long-horizon games.
2. https://arxiv.org/abs/2608.02636 — landscape: evolved skill selected in 11 of 14 settings, 9 improve on test, 55 of 388 new bests, at least one selected skill worse. Found: all four. **matches** (my text extraction lost the size of the one decline; direction only). The abstract also says parallel sampling stays 30.96 points behind the evolved skill on SpreadsheetBench, against a broad reading of F9.
3. https://arxiv.org/abs/2612.07455 — landscape: +10.6 and +12.0 points over no memory; "owner or evaluator approval". Found: both numbers; admission "by its owner or through an eligible evaluation under the configured promotion policy". **matches.** Where landscape elsewhere says S-Code "requires approval", note that approval need not be human. Preprint of 2026-12-04, author-reported.

## Component verdicts

| Component | Verdict | Reason | Evidence that would flip it |
|---|---|---|---|
| loop core | freeze (trimmed) | Needed by learning during the trial | Trial fails → cut. Thin proposer built → cut |
| native | cut | 0 runs | Real held-out result from a user |
| experiments | cut | 0 runs, no runner | A consumer of its results |
| closeout learning | keep (review-only) | Only wired path; committed shared rules | Under 3 applied rules by 2027-01-31, or the repro cases fail → cut |
| observe | cut | No consumer after probation | A consumer for exposure data with a stated decision |
| probation | cut | No supply; promotes on silence | At least 10 genuine attributable corrections a month |
| living rules | freeze | Useless alone; tied to learning | Learning cut → cut. Rule flagged stale and fixed → keep |
| equip lifecycle evolve | keep | Separate, used patch seam | No `equip patch` call in 90 days |
| skill | freeze (trimmed) | Documents the retained verbs | Trial fails → cut |

## Reproduce

Read-only scripts, counts only: `D:/temp/keepadv_detector_fix.py`, `D:/temp/keepadv_nudge_audience.py` (run with `python -X utf8 -I`). No tests ran and no `evolve` verb ran.
