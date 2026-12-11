# External comparison: self-evolution harnesses

**Conclusion.** Self-evolution works in the literature when a scored task set drives it and a held-out set gates it; most gain numbers are author-reported, and unguided self-written guidance often hurts.
This design has neither input by default: its gate is "existing pytest still passes", and this checkout records 1 harvest, 0 gate events and 0 promotions.
Recommendation: cut native, experiments, observe and probation; keep living rules and review-only closeout lessons; freeze the loop core.

Date: 2026-12-11. Sources were downloaded and read as text. "Independent" means measured by a team that did not author the mechanism. "Author" means only the authors measured it. A rerun by a competing paper counts as independent but weaker.

## Comparison

| System | What evolves | Evidence source | Gate | Reported gain | Cost | Maturity | Solo-dev fit | URL |
|---|---|---|---|---|---|---|---|---|
| **This design** | Conventions, playbooks, equipment, skill text | Transcripts, audits, closeouts, reconcile deltas | Existing pytest on baseline and candidate; optional replay on user-written cases; probation | None measured | Stop-hook import; model calls for reflection and replay | Shipped; unused in this checkout | Low as built | `dummyindex/skills/evolve/SKILL.md` |
| Meta-Harness | Harness code | Code, scores, traces | Search set; separate test set | +7.7 pts text classification; +4.7 pts on 200 IMO problems; best on TerminalBench-2 (author) | About 60 harnesses over 20 iterations | Research code | No: needs a benchmark | https://arxiv.org/abs/2603.28052 |
| AHE | Tools, middleware, memory, prompt | Task traces | Next-round task outcomes | Terminal-Bench 2 69.7→77.0% (author) | 10 iterations on 89 tasks, about 32 h | Research code | No | https://arxiv.org/abs/2604.25850 |
| ADAS | Agent code | Benchmark scores | Automatic evaluation | DROP F1 +13.6; MGSM +14.4% (author) | About $300–500 per run | Research code | No | https://arxiv.org/abs/2408.08435 |
| Darwin Gödel Machine | Its own agent code | SWE-bench, Polyglot | Automatic tests; archive | SWE-bench subset 20→50% (author) | About 2 weeks, about $22,000 per run | Research code | No | https://arxiv.org/abs/2505.22954 |
| SICA | Its own agent code | Benchmarks | Utility score (accuracy, cost, time) | 17→53% on a 50-task SWE-bench Verified subset (author) | About $7,000 for 15 iterations | Research code | No | https://arxiv.org/abs/2504.15228 |
| AlphaEvolve / OpenEvolve | Programs | Evaluator scores | Machine-checkable evaluator | Algorithm discoveries; no coding-assistant gain claimed | Large search | OpenEvolve: 7,600+ stars (README) | No | https://arxiv.org/abs/2506.13131 ; https://github.com/algorithmicsuperintelligence/openevolve |
| GEPA / `dspy.GEPA` | Prompts, text components | Traces plus a metric | Metric; Pareto front | +6% avg over GRPO, up to 35x fewer rollouts (author); also helps in third-party reruns | Metric calls; the README example sets 150 | Library; README lists 50+ production uses | Only with a metric and dataset | https://arxiv.org/abs/2507.19457 ; https://github.com/gepa-ai/gepa |
| ACE | Playbook (itemised context) | Execution feedback | Reflector and curator; no strict gate | +10.6% agents, +8.6% finance (author); below seed in AHE's rerun | Online model calls | ICLR 2026 | Weak: degrades without reliable feedback | https://arxiv.org/abs/2510.04618 |
| Dynamic Cheatsheet | Cheatsheet | Model's own solutions | None (self-curated) | Game of 24 10→99% (author) | Model calls per query | Research | Low: puzzle tasks | https://arxiv.org/abs/2504.07952 |
| Reflexion | Reflection memory | Task feedback, self-written tests | Task signal | AlfWorld +22%, HotPotQA +20%, HumanEval up to +11% (author) | Retries per task | Research | Within one task only | https://arxiv.org/abs/2303.11366 |
| ExpeL | Insights and examples | Training-task outcomes | Environment success | Beats baselines on 3 domains (author); no single figure extracted | Training pass | Research | Low | https://arxiv.org/abs/2308.10144 |
| Agent Workflow Memory | Reusable workflows | Past trajectories | LLM or label judge | +24.6% Mind2Web, +51.1% WebArena, relative (author) | Induction calls | Research | Low: web tasks | https://arxiv.org/abs/2409.07429 |
| ReasoningBank | Reasoning strategies | Self-judged successes and failures | None (self-judged) | SWE-bench Verified +4.6 / +3.4 pp on two models (author) | Extraction and retrieval | ICLR 2026 | Modest | https://arxiv.org/abs/2509.25140 |
| Voyager | Code skill library | Minecraft environment | Self-verification | 3.3x more items (author) | Open-ended run | Research | No | https://arxiv.org/abs/2305.16291 |
| SkillOpt | One skill document | Scored rollouts | Strict held-out improvement; bounded edits | SearchQA 77.7→87.3; SpreadsheetBench 41.8→80.7 (author) | Training run; no deploy-time calls | Library | Needs train/selection/test splits | https://arxiv.org/abs/2605.23904 |
| SkillOpt-Sleep | Memory and skills | Own Claude Code / Codex transcripts, replayed | Held-out gate, then user adopts | None found (unverified) | Replay on own API budget | Preview, MIT | **Closest off-the-shelf substitute** | https://github.com/microsoft/SkillOpt/blob/main/docs/sleep/README.md |
| SkillHone | Skills plus decision history | Practice probes | Role-separated evaluation | GAIA +15.8 pts (author) | Subagent runs | EMNLP 2026 industry | Low | https://arxiv.org/abs/2606.08671 |
| S-Code "Experiences" | Short lessons | A failing check that passes after an edit | Owner or evaluator approval | +10.6 / +12.0 pp over no memory on recurring tasks (author) | One model call per lesson | New, Dec 2026 | **Good pattern** | https://arxiv.org/abs/2612.07455 |
| Hermes Agent | Skills, memory | Its own sessions | Optional write approval; curator archives unused | None found (unverified); offline GEPA add-on claims $2–10 per run | Aux-model reviews | Shipped agent | Different host | https://hermes-agent.nousresearch.com/docs/user-guide/features/curator ; https://github.com/NousResearch/hermes-agent-self-evolution |
| Letta memory / "dreaming" | Memory | Recent conversations | Optional agent review | None found on the docs page (unverified) | Background subagents | Shipped | Different host | https://docs.letta.com/guides/agents/architectures/sleeptime |
| Mem0 | Extracted facts | Conversations | None | 26% relative over OpenAI memory on LoCoMo (vendor; disputed) | Low | Product | Chat memory | https://arxiv.org/abs/2504.19413 ; https://www.letta.com/blog/benchmarking-ai-agent-memory (dispute, unverified here) |
| Claude Code `CLAUDE.md` + auto memory | Notes and instructions | User corrections | None | None published | Included | Shipped, auto memory on by default | **Already installed** | https://code.claude.com/docs/en/memory |
| Codex AGENTS.md + memories | Generated memories | Prior chats | None | None published | Included | Memories off by default | High for Codex users | https://developers.openai.com/codex/memories |
| Cursor rules | Rules | User-written | None | None published | Included | Shipped | N/A | https://cursor.com/docs/rules |
| Compound Engineering | `docs/solutions/` learnings | Solved problems | Human in the loop | None found in README | Model calls | Shipped plugin, 39 skills (README) | Good for manual capture | https://github.com/EveryInc/compound-engineering-plugin |
| claude-reflect | `CLAUDE.md` rules | Corrections caught by hook | User approves each | None found in README | Small | Community plugin | **Good** | https://github.com/BayramAnnakov/claude-reflect |

## 1. Which mechanisms have independent gains?

**Supported by independent measurement**

1. Curated skills. They raise pass rate 33.9→50.5% across 18 model–harness configurations and 87 tasks. https://arxiv.org/abs/2602.12670
2. Gated skill evolution that sees failures. A controlled study found validation selected an evolved skill in 11 of 14 settings, and 9 of those improved on test. Only 55 of 388 candidates were new validation bests, and at least one selected skill got worse on test. https://arxiv.org/abs/2608.02636
3. GEPA-style reflective optimisation with a metric. Reruns by competing papers still show positive deltas. https://arxiv.org/abs/2510.04618 ; https://arxiv.org/abs/2605.23904
4. Memory of facts the agent cannot infer from code. No memory passed 11.7% of tasks, verbatim event memory 45.6%. This is one author and one synthetic profile benchmark. https://arxiv.org/abs/2608.20664

**Contradicted or null in independent measurement**

1. Self-written skills without feedback. They score below no-skill on all three tested configurations (for example −8.1 and −11.3 pp). https://arxiv.org/abs/2602.12670
2. Feedback-free rewriting. Skills lost about 15 points on SkillsBench after 30 rounds. https://arxiv.org/abs/2611.25534
3. Repository context files. LLM-written files changed success by −0.5% and −2% (not significant). Developer-written files gave +2.4% (p=0.21). Cost rose 20–23%. https://arxiv.org/abs/2602.11988
4. A second study found no correctness effect on 17 tasks and 288 runs (bounded, not zero). https://arxiv.org/abs/2607.27250
5. Automatic harness evolution. On Terminal-Bench 2.1 with tests it reached 69.7 pass@1, while parallel sampling reached 82.0 at matched budget. On disjoint tasks the average gain was +0.0. Long-horizon games were the exception. https://arxiv.org/abs/2607.12227
6. ACE as a coding-harness optimiser. A competing team measured 74.6% on SWE-bench Verified against 75.2% for the unevolved seed. https://arxiv.org/abs/2604.25850

**Author-reported only:** Meta-Harness, AHE, ADAS, DGM, SICA, SkillOpt, SkillHone, S-Code, ReasoningBank, Voyager, Reflexion, ExpeL, AWM, Dynamic Cheatsheet, probe-and-refine (+7.5 pp over no guidance on SWE-bench Verified, https://arxiv.org/abs/2606.20512). **No data found:** native host memories, compound-engineering, claude-reflect, SkillOpt-Sleep.

## 2. Gap and redundancy of this design

**Matches effective practice**

- Small scoped edits staged outside the live file. SkillOpt uses bounded edits. https://arxiv.org/abs/2605.23904
- Held-out separation in `experiment` and native runs (`dummyindex/skills/evolve/native-protocol.md:L8-L10`). This is correct practice.
- Falsifiable predictions per edit. AHE does this, and reports that self-attribution catches fixes but is blind to regressions. https://arxiv.org/abs/2604.25850
- Lessons from verified outcomes at closeout. S-Code does this, but requires approval. https://arxiv.org/abs/2612.07455

**Missing**

- A behavior-scoring gate. The default gate cannot tell a good rule from a wrong one.
- Any shipped task set. The user must write cases and graders.
- Matched-budget baseline (retry or sample instead of evolve). https://arxiv.org/abs/2607.12227
- Per-item paired comparison with a significance test. An aggregate gate admits regressions and noise wins. https://arxiv.org/abs/2609.36043

**No external counterpart or evidence**

- Eight-state probation with promotion on "no correction seen". No reviewed system promotes on silence. This is a statement about the sources listed here, not an exhaustive search.
- Keyed HMAC ledger, exposure log and hostile-text filter. These are privacy and safety plumbing, not a source of gain.
- AHE's ablation found the gain in tools, middleware and memory, and none in prose system-prompt edits. This design evolves prose only. https://arxiv.org/abs/2604.25850

## 3. Overlap with native memory

Claude Code auto memory is on by default. It records corrections and confirmed approaches as `feedback` notes and loads the first 200 lines or 25 KB of `MEMORY.md`. It is machine-local. `CLAUDE.md` is shared through the repo and is "context, not enforced configuration". https://code.claude.com/docs/en/memory

So the capture-correction and remind-next-session path (observe, attribution, probation block) largely duplicates auto memory.

What native memory does not do, and this design does:

1. Hash the source files behind a rule and report the rule as stale when they change (`dummyindex/evolve/living_rules.py:L139-L168`). This is the most distinctive part and matches the repo's drift mission.
2. Bind a verdict to exact bytes, and roll back several files. Git covers much of this.
3. Feed Claude and Codex evidence into one store.
4. Run a check before adoption. The check is weak (finding F1).

Native tooling also covers part of the evaluation: `claude plugin eval` (v2.1.269+) runs cases with and without a plugin and gates CI on the score. It applies to plugin skills, not to `.context/conventions/`. https://code.claude.com/docs/en/plugin-evals

Cursor: the current rules page lists rules and `AGENTS.md` and no memories feature. Third-party posts say automatic Memories were removed in v2.1 (unverified). https://cursor.com/docs/rules

## 4. Build or buy, and the minimum version

**Buy:** SkillOpt-Sleep covers harvest → replay → held-out gate → staged adopt for Claude Code and Codex transcripts, with an optional per-task no-regression rule. It is a preview, costs replay tokens, and publishes no gain figure that I found. Use claude-reflect for correction → `CLAUDE.md` with approval. Use `claude plugin eval` for skill evaluation. None replaces source-hash staleness.

**Minimum viable version in this repo**

1. `living_rules.py`: guarded rule block plus staleness report.
2. `evolve_learning.py` closeout path: propose one lesson with cited evidence, and require user approval of the diff. Remove auto-apply.
3. `evolve_promotion.py` or plain git for recovery. `evolve_gate.py` only as a non-regression check, and named as such.
4. `equip patch` (`lifecycle/evolve.py`).
5. A short skill file.

## 5. Preconditions for effective self-evolution

1. An automatic scorer: tests, a verifier, or an environment signal. ACE reports degradation without it. https://arxiv.org/abs/2510.04618
2. A task set split into search, selection and held-out test. SkillOpt uses all three. https://arxiv.org/abs/2605.23904
3. Volume and repeated runs: 89 tasks × 10 iterations (AHE), about 60 harnesses (Meta-Harness), 80 iterations (DGM). 17 tasks only bounded effects to within about 10–15 pp (https://arxiv.org/abs/2607.27250).
4. Recurring tasks, so a lesson gets reused. Gains are largest on near-transfer. https://arxiv.org/abs/2612.07455
5. A budget for rollouts.

My own estimate, not from a source: to detect a 5-point gain with a paired test (20% discordant pairs, 80% power, α=0.05) needs about 600 paired tasks. A 15-point gain needs about 70.

**A solo project does not have these now.** In this checkout `.context/gc/evolution.jsonl` holds one line (a harvest of 220 items) and no gate or promote event. The one closeout learning event in `.context/gc/learning/` is still `prepared`. No managed rule is in the live conventions. `.context/cache/evolution/` is absent, and the evidence Stop hook is not installed in this repo's settings. The cache is gitignored and history was cleaned once, so this does not prove the loop never ran elsewhere. The repo does have a large test suite, but it tests the CLI code, not whether guidance changes agent behavior.

## Findings

### F1. The gate cannot reject a wrong guidance edit
`dummyindex/evolve/evolve_gate.py:L396-L407` — **high** — The gate cannot reject a wrong or useless guidance edit.
Evidence: A pass needs only a passing candidate arm. Requested tests need only be existing `tests/*.py` files (`:L165-L175`); nothing requires them to read the target. Without `--tests`, `evolve apply` picks tests by path substring (`:L176-L190`). `dummyindex/skills/evolve/SKILL.md:L80-L82` states that model improvement is unmeasured.
status: open

### F2. Closeout learning applies without approval
`dummyindex/evolve/evolve_learning.py:L396-L419` — **high** — Closeout learning writes a model-authored rule into a tracked convention file with no approval step.
Evidence: A non-`chat:` event with verdict `pass` calls `promote_files` at once, in the working tree (no commit). The learner also picks the gate tests; with none the verdict is `blocked`. Unguided self-written guidance is null to negative externally (https://arxiv.org/abs/2602.12670, https://arxiv.org/abs/2602.11988). No harm is recorded here.
status: open

### F3. No adoption in this checkout
`.context/gc/evolution.jsonl:L1-L1` — **high** — The 8,177-line subsystem has no recorded adoption in this checkout.
Evidence: One harvest record; zero gate, promote or rollback records; one learning event still `prepared`. The evidence Stop hook is not installed here (see the Stop-hook finding).
status: open

### F4. Replay has no cases
`dummyindex/skills/evolve/native-protocol.md:L8-L10` — **medium** — Native and experiment replay are methodologically sound but have no shipped cases and no run record here.
Evidence: They need user-authored development and held-out cases plus graders. Selection has no significance test (`dummyindex/skills/evolve/replay-protocol.md:L48-L60`; compare https://arxiv.org/abs/2609.36043).
status: open

### F5. Probation reads silence as safety
`dummyindex/evolve/probation/constants.py:L1-L12` — **medium** — Probation treats absence of detected corrections as evidence of no harm.
Evidence: All thresholds are marked uncalibrated. At 10 clean sessions the stated 95% harm bound is still about 26%, and the detector is a regex prefilter plus model attribution.
status: open

### F6. Stop hook is opt-out
`dummyindex/context/hooks.py:L217-L226` — **medium** — The shipped hook template includes an async Stop hook that imports transcripts whether or not the user uses evolve.
Evidence: Its only self-gate is that the `dummyindex` CLI is on PATH (`:L96`). It is not installed in this repo: `.claude/settings.json` has two Stop hooks and neither calls `evolve`, and `.claude/settings.local.json` and the user settings have no `evolve` hook. A kill switch exists (`DUMMYINDEX_EVOLUTION=0`).
status: open

### F7. Duplicates host memory
https://code.claude.com/docs/en/memory — **medium** — Correction capture and next-session recall duplicate host auto memory.
Evidence: Auto memory is on by default and stores `feedback` notes from corrections.
status: open

### F8. An off-the-shelf loop exists
https://github.com/microsoft/SkillOpt/blob/main/docs/sleep/README.md — **medium** — An MIT preview tool implements the same loop with a behavior-scoring held-out gate.
Evidence: Its documentation describes harvest, replay, gate and adopt. Its gain on real workloads is unverified.
status: open

### F9. No support for more automation
https://arxiv.org/abs/2607.12227 — **medium** — Further investment in automatic harness evolution lacks support for coding tasks.
Evidence: Matched-budget retry beats it on Terminal-Bench 2.1, and the held-out gain is about zero.
status: open

### F10. Staleness check is distinctive
`dummyindex/evolve/living_rules.py:L139-L168` — **info** — Source-hash staleness for managed rules has no counterpart in the native tools reviewed.
Evidence: The function compares each rule's recorded source digests with current bytes.
status: open

### F11. Equip evolve is only patching
`dummyindex/context/domains/equip/lifecycle/evolve.py:L30-L68` — **info** — "Equip evolve" is an exact-once patch seam, not self-evolution.
Evidence: It matches the earlier decision against a trigger-accuracy evolve loop.
status: open

## Component verdicts

| Component (approx. size) | Verdict | Condition | External basis | Evidence that would flip it |
|---|---|---|---|---|
| Loop core: `evolve.py`, gate, promotion, CLI (~2,500 lines) | freeze | No new work | Gating works only with scored held-out tasks (SkillOpt, harness-rethink) | To keep: a behavior eval is wired in and shows a held-out gain. To cut: no gate event in a further 2–3 months |
| Native (`evolve_native*.py`, ~850) | cut | - | `claude plugin eval`, SkillOpt-Sleep; no cases exist | 20+ development and 20+ held-out cases are written and 3 runs show a repeatable gain |
| Experiments (`evolve_experiments.py`, ~750) | cut | - | GEPA and SkillOpt are maintained libraries for this | Same as native |
| Closeout learning (`evolve_learning.py`, ~510) | keep | Review-only: remove auto-apply | S-Code: verified-failure lessons with approval | Users reject most proposals, or auto memory already holds them |
| Observe (`observe/` + `evidence.py`, ~1,900) | cut | Rewire `harvest` first | Native memory captures corrections; feeds mainly probation and harvest | Evidence that native memory misses corrections that later recur |
| Probation (`probation/` + CLI, ~1,550) | cut | - | No external support for promotion on silence | A controlled run shows promoted rules reduce repeat corrections against auto memory alone |
| Living rules (`living_rules.py`, ~170) | keep | - | ACE-style itemised, incremental entries; no native staleness check | Rules are never created, or reconcile already covers staleness |
| Equip lifecycle evolve (`lifecycle/evolve.py`, 68) | keep | - | Plain versioned patching; unrelated to self-evolution | The equip manifest drops ownership hashes |
| Skill `dummyindex-evolve` (~310 non-blank lines) | freeze | Trim to the kept paths | Compact, focused skills do better (SkillsBench) | The loop core flips to keep or cut |

Removal order matters: `evolve.harvest` reads the ledger through `evidence.py`, and `memory session-start` calls the probation block. I did not trace every dependency, so check imports before cutting.

## Limits

- Numbers come from abstracts or from text extracted from arXiv HTML. I did not reproduce any result.
- Several sources are recent preprints without peer review.
- Searches were not exhaustive. `harness-forge`, cited in the repo notes, was not found (unverified).
- `skill-evolver`, named in the repo specs, was not searched (unverified). For Continual Harness (arXiv 2605.09998) I fetched the paper but did not check the specs' claims about it (unverified).
- I read the design documents and key code paths, not all 8,177 lines. I ran no tests and no `evolve` verb.
