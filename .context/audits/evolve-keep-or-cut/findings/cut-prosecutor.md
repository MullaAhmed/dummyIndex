# Cut prosecutor, round 1: evolve-keep-or-cut

**Strongest claim: take cut A (all of `dummyindex/evolve/`, 8,177 `.py` + 401 `.md` lines). Cut C keeps about 3,000 lines with 0 realized value, a self-approving auto-apply, and a stranded staged file that `apply` + `promote` can use to revert later doc edits if the tests pass (code read).**
**Biggest concession: the one rule the loop produced (`tree-node-stub-contract`) is accurate, and source-hash staleness is a real idea that reconcile does not have.** Neither needs the 8,177 lines.
Line numbers come from the working tree. `†` means accepted, not re-verified. I ran no tests and no `evolve` verb.

## New evidence (not in round 0)

- **N1. A rerun can silently revert doc edits (code read, not executed).** The staged `data-access.md` is a whole-document copy from before later edits (`git diff --no-index`: 15 insertions, 27 deletions; `7c0ea75` changed the live file on 2026-11-19). `evolve apply` plus `evolve promote` on that run never re-reads `expected_sha256`: it is checked only at staging (`evolve_learning.py:L199-L200` returns early; `living_rules.py:L74`). The run name is accepted (`evolve.py:L879-L895`). The gate takes the *current* bytes as baseline (`evolve_gate.py:L330,L357`) and auto-selects `tests/context/build/test_conventions.py`, which tests CLI code, not the doc. A pass lets `promote` write the old document over the new one (`evolve_promotion.py`, `promote_files`).
- **N2. The stranded event cannot be resumed here.** `--next` lists only `state == "pending"` (`evolve_learning.py:L166`), so a `prepared` event never resurfaces. Finishing it by ID fails too: `core.autocrlf=true` gave the evidence receipt 52 CRLFs, so its hash is `db2a0a67ae`, not the recorded `6ff11bd64d` (the LF bytes match exactly). `_verify_evidence` (`evolve_learning.py:L171-L178`) then raises.
- **N3. The "gate" is model-chosen.** The reflection must say `verified: true`, written by the model itself (`evolve_learning.py:L205`). The model also names the tests (`evolve_learning.py:L494`, `cli/evolve.py` learning verb). A pass applies at once (`evolve_learning.py:L396-L415`).
- **N4. The squash does not explain zero promotions.** `git show 376e06d:.context/gc/evolution.jsonl` has 1 line. The ledger is append-only and committed.
- **N5. Closeout learning yield: 1 event from 9 closeout receipts, 0 applied.** All 9 receipts have 0 transfers.
- **N6. The spec'd gate is absent from the current gate** (history is squashed, so an earlier build is `unverified`). `self-improvement-loop/spec.md` promises trigger suites, pytest and `ruff`. The gate has only `baseline-pytest` and `candidate-pytest` (`evolve_gate.py:L396-L407`).

## Status of round-0 findings

| Finding | Stance | New status | Basis |
|---|---|---|---|
| realized-value F1 nothing adopted | concur | confirmed | 1-line ledger; no block in live `data-access.md`; N4 |
| realized-value F2 agent text as correction | concur | confirmed† | transcripts not re-read |
| realized-value F3 machine text seeds rule | concur | confirmed | `probation/sync.py:L228-L235` sets `origin="human"` |
| realized-value F4 nudge ignored | concur | confirmed† | transcripts not re-scanned |
| realized-value F5 candidate stranded | concur | confirmed | cannot resume on this checkout (N2); why it stopped on 2026-11-08 is `unverified` (older code wrote the event: it has no `status` key) |
| realized-value F6 loop stopped at harvest | concur | confirmed | run folder holds only `harvest.json` |
| realized-value F7 native never ran | concur | confirmed† | only entry `evolve_experiments.py:L372`; transcripts not re-scanned |
| realized-value F8 no measured gain | concur | confirmed | `evolve_gate.py:L63` |
| realized-value F9 repo skips own observer | concur | confirmed | 0 matches for `evolve evidence` in `.claude/settings.json` |
| realized-value F10 equip patch is separate | concede | confirmed | `context/domains/equip/__init__.py:L63`; no evolve-package import |
| over-engineering native `delete:` | concur | confirmed | one lazy inbound edge |
| over-engineering experiments `delete:` | concur | confirmed | callers: CLI and native only |
| over-engineering Stop hook `yagni:` | concur | confirmed | `hooks.py:L222` |
| over-engineering probation `yagni:` | concur | confirmed | `probation/constants.py:L1-L12` |
| over-engineering CLI preamble `shrink:` | concur | confirmed† | moot under A |
| over-engineering `expose_case` | concur | confirmed | importers are native and experiments only |
| over-engineering `load_candidates` | concur | confirmed | only `evolve.py:L47,L778` |
| over-engineering 5 constants, `_section_date` | concur | confirmed† | `_section_date` has only its definition (`evolve.py:L262`); constants not checked |
| over-engineering `enqueue_learning` args | concur | confirmed† | moot under A |
| over-engineering 600-line files | concur | confirmed | `wc`: 908, 880, 753, 621 |
| over-engineering scope note: cutting observe needs an `evidence.py` rewrite | dispute | refuted | `evidence.py` can be deleted whole (D3) |
| architecture skill folders orphaned | concur | confirmed | `family_write.py:L38`, `uninstall.py:L131,L160` |
| architecture kept callback breaks closeout | concur | confirmed | `context/cli/__init__.py:L95-L106` |
| architecture 7 outside test files | concur | confirmed | module-level imports in all 7 |
| architecture boundary test hard-codes evolve | concur | confirmed† | file not opened |
| architecture `learning_reflection` dropped | concur | confirmed | `proposals/closeout.py:L154-L162`; keep the key |
| architecture shared parts survive | concur | confirmed | but `lesson_to_delta` and `rules_in` lose their last callers |
| architecture queued `chat:` events can promote | concur for C | confirmed | `evolve_learning.py:L243,L357`; moot under A |
| architecture `digest` drags in observe | concur | confirmed | `evolve_learning.py:L20`, `evidence.py:L39` |
| architecture native + experiments leaf | concur | confirmed | import map |
| architecture equip edge one-way | concede | confirmed | `evolve_gate.py:L233-L239` |
| architecture hooks self-heal local only | concur | confirmed† | `context_upgrade.py:L529-L533` seen; global path not checked |
| architecture `RetiredPath` seam | concur | confirmed | `build/upgrade.py:L311` |
| architecture kill switch partial | concur | confirmed† | not re-checked |
| architecture almost no activity | concur | confirmed | N4, N5 |
| landscape F1 gate cannot reject wrong rule | concur | confirmed | `evolve_gate.py:L396-L407`, N3, N6 |
| landscape F2 apply without approval | concur | confirmed | `evolve_learning.py:L396-L415` |
| landscape F3 no adoption | concur | confirmed | N4 |
| landscape F4 replay has no cases | concur | confirmed† | doc not opened |
| landscape F5 silence read as safety | concur | confirmed | constants; `evolution-probation-lifecycle/spec.md` L7 (0.2589 at n=10) |
| landscape F6 Stop hook opt-out | concur | confirmed† | install path not re-read |
| landscape F7 duplicates host memory | concur | confirmed† | docs page not fetched |
| landscape F8 off-the-shelf loop exists | concur | confirmed† | README not fetched |
| landscape F9 no support for more automation | concur | confirmed | external check 3 |
| landscape F10 staleness check distinctive | dispute in part | disputed | no spine caller, 0 blocks, whole-file hash (D4) |
| landscape F11 equip evolve is patching | concede | confirmed | same as realized-value F10 |

## D1. Closeout learning: **cut the code**

- Yield: N5. The one event cannot be resumed here (N2) and its staged file is a hazard (N1).
- Auto-apply is self-approval (N3).
- "Proposal-only" is the weakest option. The only approval verb is `evolve promote`, with 0 observed calls†. `--next` hides `prepared` events (N2). A proposal queue would strand like the current one.
- Replacement with 0 code: skill text in `build`, `gc` and `audit` that says "if closeout verified a lesson, show the user the convention diff and ask". Git is the review and the rollback.
- "Wired into `build` and `gc`" is not a keep argument. The wiring is one callback and two `functools.partial` lines (`context/cli/__init__.py:L95-L106,L155-L160`).
- Concession: the rule text is right. `navigation_refresh.py:L36-L72` does treat a node without `confidence == "EXTRACTED"` or a template `abstract` as authored. Add it by hand if the user wants it. Do **not** promote the staged file.

## D2. Loop core: **cut**

- 0 gate events, 0 promotions, 0 rollbacks (N4). The single `harvest` (2026-08-23) was never diagnosed.
- It cannot reject a wrong rule (landscape F1). Fixing that needs a scored task set, not code. `meta-harness-alignment/spec.md` already names task-outcome quality as the missing "prize" and does not build it.
- "Learning and probation reuse the core" is circular. Both dependents have 0 value.

## D3. Observe and probation: **cut now**

- Zatanna and Nightwing disagree on a premise, not a fact. Zatanna deletes `evidence.py`; Nightwing keeps it. Delete it, and no rewrite is needed. Zatanna is right on the plan.
- Zatanna's "4 lines + harvest block" is incomplete under C. Also needed: the `evidence` verb (`cli/evolve.py:L62`), the Stop hook (`hooks.py:L215-L226`), and the **module-level** import `cli/evolve.py:L19` of `evolve_probation`. Missing the last one breaks every `evolve` verb, including `learning --next`.
- Freeze is not free: the Stop hook runs on every turn, and SessionStart keeps nudging (399 times, 0 actions†).

## D4. Living rules: **cut**

- `rule_status` has 3 callers, all inside evolve: `cli/evolve.py:L153`, `evolve.py:L505`, `evolve_experiments.py:L316`. No hook, `reconcile` or SessionStart path calls it. A search of `context/build` and `context/cli` for `rule_status`, `rules_in` and `dummyindex:rule` finds nothing.
- Blocks are written only by learning and probation through `plan_rule`. Without them it checks nothing. The live conventions hold 0 blocks†.
- Reconcile does not cover this. Concede that.
- It is coarse: it hashes whole source files (`living_rules.py:L44,L154`), so any edit flags a rule whose cited behavior still holds. Both sources of the only candidate rule were edited after 2026-11-08, yet `navigation_refresh.py` still behaves as the rule says.
- Separately, it hashes raw bytes with no newline normalization, so a CRLF checkout can raise a false stale (the N2 mechanism).
- If the user wants staleness later, write it into reconcile with newline normalization. That is new work, not a reason to keep 168 lines now.

## D5. Skill `dummyindex-evolve`: **cut**

0 invocations in retained transcripts†. Its description costs context in every session. With D1 to D4 it documents nothing.

## D6. Why zero use: **design, with age as a partial excuse**

| Evidence | Reading |
|---|---|
| Core ran `harvest` on 2026-08-23, 16 weeks ago; no `diagnose` followed | not too new |
| N4: 1 ledger line at the squash | squash hides no promotions in this ledger |
| 399 nudges, 0 `attribute` calls† | invoked and ignored |
| 4 manual steps (`harvest`, `diagnose`, `apply`, `promote`) | friction |
| N2: `prepared` events never resurface | unfinished work is invisible |
| Author's repo has no Stop observer (realized-value F9) | not dogfooded |

Conceded limits: probation is about 5 weeks old; transcripts last about 30 days; other users and the earlier Linux machine are `unverified`. Age does not help probation much: it got 0 attributions, so 0 items can age toward promotion.

## Weak keep arguments

| Argument | Answer |
|---|---|
| Sunk cost (18 commits, tests pass) | Passing tests show the code does what it says, not that anyone needs it. 289 cases and 103.5 s per run are a cost†. |
| "Will be used later" | The precondition is a scored held-out task set. realized-value F8 found none, and `meta-harness-alignment/spec.md` leaves the task-outcome "prize" out of scope. |
| "Others depend on it" | The dependents are evolve itself. Outside it: 3 lazy imports. |
| `shared/lesson`, `EvolveError`, `project_lock` are needed | True, and they live in `context/shared`. They survive A. |
| Git recovery makes keeping cheap | It also makes cutting cheap. |

## A against C

| | A | C |
|---|---|---|
| `.py` deleted | 8,177 | about 5,027 |
| Still carried | 0 | about 3,150 `.py`, about 157 skill `.md`, 1,764 test lines (`test_evolve` 352, gate 204, learning 587, CLI 621) |
| Realized value of what stays | n/a | none |
| Effort (architecture estimate) | 1.5-2 days | 1.5-2.5 days |
| Extra traps | skill retirement, tombstone | same, plus `cli/evolve.py:L19`, `chat:` guard, N1, N2 |

- **What in C has realized value?** `harvest`: 1 run, never consumed. `learning --next`: 2 calls†, 0 applied. Gate, promotion, rollback: 0. Living rules: 0 blocks. `evolve.py` candidate parsing: 1 machine run. Total adopted output: 0.
- **Cost to fix F2 in C:** delete about 20 lines (`evolve_learning.py:L396-L415`); the manual path already exists. Then add about 15 lines to surface `prepared` events, newline-normalize two hashes, and re-check the baseline at `apply` (N1). About 40-60 changed lines plus tests (estimate).
- **Cost to fix F1:** no line count fixes it. Renaming "gate" to "non-regression check" is honest but still approves wrong rules.
- **Net:** C pays about 5,000 carried lines to keep a human-approval step that `git diff` already gives. A wins.

## Removal safety list

| Trap | Verdict | Step under A |
|---|---|---|
| 1. Installed `dummyindex-evolve` folders stay | **true** | Add a retired-skill list that install and uninstall both visit. Link-mode installs need both halves: unlink the `.claude` alias symlink, and run `ownership.remove_family` on the canonical `.agents` folder (families come from `link/families.py:L20-L21`; symlink branch in `uninstall.py` `_remove_skill_family`). Keep the fingerprint at `legacy_fingerprints.py` (`"dummyindex-evolve"` entry). Add one test. |
| 2. Kept `_closeout_learning` fails every closeout | **true**: the import fails before the "no reflection" early return, so exit 1 | Delete the callback and both `partial` registrations in the same commit. `after_closeout=None` prints `learning: none`. |
| 3. Queued `chat:` events reach conventions | true for C only | Under A no code reads them. Under C, add the `ignored` guard. |
| 4. **New:** old installed `build`/`gc` skill text still runs `evolve learning --next` | likely. Skills are re-copied by `install`; `context upgrade` refreshes hooks and equipment only† | Keep a tombstone `evolve` verb for one release: print "removed", exit 0 (about 8 lines). It also quiets stale global Stop hooks. |
| 5. **New:** stranded staged document (N1) | true by code read | A removes the verbs. Also delete `.context/gc/evolve/learning-0b8ce7d2c87d70a7833d/` and its event, with user approval. Under B or C this must be fixed first. |
| `session_block=None` | safe: `context/cli/memory.py:L58` returns early | Drop the `partial`. |
| Old `learning-failed` records | safe: `learning_line(None)` prints `learning: none` | none |

Order: (1) retirement list and tombstone; (2) unwire `cli/__init__.py` and the Stop hook; (3) delete package, skill and tests; (4) edit skill docs; (5) run the full suite.

## Exact cut list

**Delete (product, 8,578 lines):**
- `evolve/`: `evolve.py` 908, `cli/evolve.py` 880, `cli/evolve_probation.py` 153, `evolve_experiments.py` 753, `evolve_native.py` 621, `evolve_native_snapshot.py` 153, `evolve_native_response.py` 80, `evidence.py` 536, `evolve_gate.py` 543, `evolve_learning.py` 511, `living_rules.py` 168, `evolve_promotion.py` 138, `observe/` 1,341, `probation/` 1,390, `__init__.py` files 2.
- `skills/evolve/`: `SKILL.md` 157, `native-protocol.md` 118, `replay-protocol.md` 81, `probation-protocol.md` 45.

**Delete (tests):** `tests/evolve/` (5,454), `tests/context/cli/test_closeout_exit_codes.py` (160, move any non-learning cases first†).

**Edit:** `context/cli/__init__.py`; `context/enums.py:L160` and `help.py` evolve block (after the tombstone release); `hooks.py:L215-L226`; `output/instructions.py:L119`; `skills/__init__.py:L14`; `pyproject.toml:L116`; installer (retirement); `build/upgrade.py` (`RetiredPath` for `cache/evolution`, `cache/evidence-sources.json`); `build/SKILL.md:L180`, `gc/SKILL.md:L76-L78`, `audit/SKILL.md`, `audit/closeout.md`; 6 other outside test files, `test_hooks.py:L1435-L1550`, `test_import_boundaries.py`, `test_install_ownership.py`, `tests/data/skill-budget.txt:L4`, `repo-style-budget.txt:L56-L59`; docs. Remove `features/{evolution,observe,probation}` with the CLI.

**Optional follow-up:** `lesson_to_delta` and `shared/lesson/rules.py` become dead. `validate_lesson` does not.

**Keep:** `context/shared/lesson` validator (`equip/lifecycle/library.py:L19`, `proposals/closeout.py:L157`); `EvolveError`, `project_lock`, `safe_file` (closeout, gc, build loop; do not rename); `equip/lifecycle/evolve.py`; acceptance of the `learning_reflection` manifest key; committed `.context/gc/` history except trap 5.

## Concessions

1. Equip patch: keep. It is a different mechanism with real use.
2. `shared/lesson` validator, `EvolveError`, `project_lock`: keep.
3. Source-hash staleness: a good, distinct idea. Reconcile lacks it.
4. Closeout lessons: worth keeping as an agent habit with user approval. The one rule is accurate.
5. Safety plumbing (keyed IDs, hostile-text filter, receipt-bound promote) is careful work. It protects a path with no yield.
6. Held-out separation in replay is correct practice (landscape).

## External reference checks

Pages were fetched with `curl` from arxiv.org (abstract and full HTML). WebFetch exists here only as a subagent, which the brief forbids.

| URL | landscape says | I found | Result |
|---|---|---|---|
| https://arxiv.org/abs/2602.12670 (v4) | self-written skills score below no-skill on all three configurations, e.g. −8.1 and −11.3 pp | Same: −8.1, −11.3, −11.5 pp. Caveat: the agent wrote the skills *before* solving, with no outcome feedback. This is weaker evidence against post-outcome closeout lessons. | matches |
| https://arxiv.org/abs/2602.11988 (v3) | LLM context files −0.5% and −2% (not significant); developer files +2.4% (p=0.21); cost +20-23% | Same. Omitted by landscape: developer files beat LLM files significantly (p=0.038), and the abstract calls context files useful for non-standard practices. Both favor curated narrow rules. | matches |
| https://arxiv.org/abs/2607.12227 (v4) | 69.7 vs 82.0 pass@1 at matched budget with tests; disjoint gain +0.0; long-horizon games are the exception | Same (Table 2 and Table 3). | matches |

## Verdicts

| Component | Verdict | Reason | Evidence that would flip it |
|---|---|---|---|
| 1 loop core | cut | 0 gates or promotions; cannot reject a wrong rule | a scored held-out task set wired in, with one gain |
| 2 native | cut | 0 runs† | a real run with a held-out gain |
| 3 experiments | cut | 1 spec, 0 runs†; no shipped executor | same |
| 4 closeout learning | cut (replace with skill text) | 1 of 9 closeouts, 0 applied, N1-N3 | users with `applied` events they kept |
| 5 observe | cut | feeds only dead consumers; per-turn cost | at least 50% genuine corrections and 1 adopted rule |
| 6 probation | cut | 0 items; ignored nudges | 1 genuine item later promoted |
| 7 living rules | cut | no spine caller, 0 blocks | a real managed block caught stale, with no false alarm |
| 8 equip lifecycle evolve | keep | not part of the loop | no `equip patch` call in 90 days |
| 9 skill | cut | nothing left to drive | any core component stays (then trim) |
