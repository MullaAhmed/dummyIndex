# Realized value — evolve-keep-or-cut

**No adopted value.** 0 promotions, 0 rollbacks, 0 demotions, 0 managed rule blocks in any commit, 0 A/B or held-out results.
Total output: 1 harvest (220 items, never diagnosed), 1 staged candidate (never gated), 82 captured "human corrections" in a second repo (at least 79 machine-authored) with 0 attributions.
The one live behaviour is a SessionStart nudge: injected 399 times from 2026-11-12 to 2026-12-09, acted on 0 times.

"Repo B" is a second local project under `D:/Projects/` that has the Stop hook installed (backend and frontend `.context/`). Only counts are reported here. Its ledger is local and gitignored.

## Timeline

| Date | Event |
|---|---|
| 2026-08-07 | `6ac46aa`: decision to keep equip-eval a reporter, not an optimizer. |
| 2026-08-23 | One `harvest` run: 220 items (152 `adoption_miss`, 68 `reconcile_delta`). No `candidates.jsonl`. |
| 2026-09-03 | `376e06d` "clean history". Earlier evolve state may be squashed. |
| 2026-11-08 | One closeout learning event is queued and stops at `prepared`. Probation lifecycle lands (`cbed506`). |
| 2026-11-12 → 12-09 | Repo B: observe ledger fills; 399 probation nudges. |
| 2026-11-19 | `7c0ea75` (#32) moves evolve to `dummyindex/evolve/`. |

## Counts

| Stage | This repo | Repo B backend | Repo B frontend |
|---|---|---|---|
| runs | 1 harvest + 1 learning run | Stop-hook imports, 315 sessions | Stop-hook imports, 4 sessions |
| raw signals | 220 harvest items | 82 corrections, 94 exposure rows | 2 tool outcomes, 0 corrections |
| attributed | 0 | 0 | 0 |
| candidates | 1 | 0 | 0 |
| staged | 1 | 0 | 0 |
| gated | 0 | 0 | 0 |
| promoted | 0 | 0 | 0 |
| discarded / rolled back / demoted | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| stuck | 1 candidate, 1 harvest | 82 `open` corrections | none |

Closeout learning status: `applied` 0, `evaluated` 0, `blocked` 0, `no_entry` 0, `pending` 1 (state `prepared`), `ignored` 0, `failed` 0. Receipts never persist this field (`dummyindex/evolve/evolve_learning.py:458-463`), so `.context/gc/learning/` is the only record.

Evolve commands in 2,194 retained Claude transcripts: `learning --next` 2 (repo B and a sibling worktree), `probation report` 1 (a dev test on an empty folder). `harvest`, `diagnose`, `apply`, `promote`, `rollback`, `discard`, `attribute`, `experiment`, `rules`, `utility`: 0. `/dummyindex-evolve` skill or slash calls: 0. `evidence` runs from the Stop hook, not from a tool call.

## Findings

### F1. Nothing was ever adopted
`.context/gc/evolution.jsonl:L1-L1` — **high** — The decision history holds 1 line, kind `harvest`; there is no `gate`, `promote`, `rollback` or `discard`.
Evidence: `git log --all` shows one commit for the file (`376e06d`). `git log --all -G'dummyindex:rule' -- .context/conventions` returns no added or removed rule block. All convention rules in this repo are therefore hand-written or reconcile-written, not promoted.
status: open

### F2. The correction detector captures agent messages as human corrections
`dummyindex/evolve/observe/importer.py:25-62` and `:262-281` — **high** — The filter is a keyword regex (`wrong|instead|correction|...`) over any user row; pasted agent output is not excluded, and the row is stamped `origin: human`.
Evidence: all 82 repo B corrections were re-read at their stored byte offsets. 76 are sub-agent reports, 1 is an agent message, 2 are other dummyPlane messages, 3 are other text (1 clear human correction, 1 terminal paste, 1 pasted test sheet). 56 of the 57 corrections with attribution candidates are sub-agent reports. This is one host that relays agent text as pasted input; precision elsewhere is `unverified`.
status: open

### F3. Machine text can seed a "human" rule
`dummyindex/evolve/probation/sync.py:227-240` — **high** — An attributed correction is enqueued with `origin="human"` without any check on who wrote it.
Evidence: code path plus F2. It has never fired (0 attributions), so the risk is latent.
status: open

### F4. The probation nudge is injected and ignored
`dummyindex/evolve/probation/render.py:40` and `:131-142` — **high** — The only consumer step depends on the host running `evolve attribute --next`, and it never has.
Evidence: 399 `SessionStart` attachments in 397 transcript files of repo B and its worktrees carry `Next: dummyindex context evolve attribute --next`. The injected block is a rule header with zero rules plus that line. Repo B `ledger.json` has `attributions: []`, `probation/` holds only `_state.json` (`consumed: 0`, `routed: 0`, `last_report: null`), and no transcript contains an `attribute` call. Why hosts ignore it is `unverified`.
status: open

### F5. The only candidate is stranded
`.context/gc/learning/0b8ce7d2c87d70a7833d60e3a432af02a57151c054dfd80c23a854fd7faa84e1.json` — **medium** — Rule `tree-node-stub-contract` has sat at `state: prepared`, `verified: false` since 2026-11-08.
Evidence: the run folder has `candidates.jsonl`, `harvest.json` and `staged/0/.context/conventions/data-access.md` (5,690 bytes, so it is not empty), but no `gate-0.json`. The live `data-access.md` has no such block, and a search of conventions, feature specs and playbooks finds no copy of its text. Why the gate never ran is `unverified`.
status: open

### F6. The manual loop stopped after step one
`.context/gc/evolve/20260823T060546Z/harvest.json` — **medium** — 220 collected items produced 0 diagnoses.
Evidence: the folder holds only `harvest.json`; `flipped_predictions` is 0 because no prediction exists.
status: open

### F7. Native execution and experiments never ran
`dummyindex/evolve/evolve_experiments.py:372` (the only entry into `evolve_native`) — **medium** — No experiment run exists in any inspected repo.
Evidence: one spec exists (`.context/proposals/agent-language-policy/experiment.json`); its checklist line 12 says "authored and key-checked, not run". No `experiment` call in transcripts.
status: open

### F8. No measured improvement exists
`dummyindex/evolve/evolve_gate.py:61-63` — **medium** — The gate itself records "model behavior improvement unmeasured".
Evidence: `benchmarks/` has 0 tracked files and only compiled caches on disk, and no replay or held-out result file was found. The only measured numbers nearby argue against a closed loop: trigger accuracy was 1.00 in every cell, so there was no headroom (`.context/proposals/meta-harness-alignment/spec.md`, Intent).
status: open

### F9. This repo does not run its own observer
`dummyindex/context/hooks.py:216-226` — **medium** — The Stop hook entry for `evolve evidence` is absent from this repo's `.claude/settings.json`.
Evidence: no `.context/cache/evolution/` here, and no probation nudge in this repo's own transcripts.
status: open

### F10. The equip "evolve" file is a different thing, and is used
`dummyindex/context/domains/equip/lifecycle/evolve.py:27-68` — **info** — It is the `equip patch` verb, not part of the self-evolution loop.
Evidence: caller `dummyindex/context/cli/equip/verbs.py:311`; 1 real `equip patch` call seen (2026-11-12). Repo B has item versions up to 1.2.4; whether patch or refresh caused them is `unverified`.
status: open

## Limits

- Claude transcripts are retained for about 30 days. Usage before that, and on the earlier Linux machine named in the harvest citations, is `unverified`.
- Codex transcripts were not scanned.
- History before `376e06d` may be squashed.
- `~/.dummyindex/evidence.key` exists (2026-11-08); it proves only that something requested a key.

## Verdicts (realized value only; carrying cost and removal blast radius are other auditors' questions)

| # | Component | Verdict | Reason | Evidence that would flip it |
|---|---|---|---|---|
| 1 | loop core (`evolve`, gate, promotion, `evidence`, CLI) | freeze | 0 promotions, but learning and probation reuse its gate and promoter. | Flip to **keep**: 1 gated, promoted rule that survives 30 days. Flip to **cut**: components 4 and 6 are removed. |
| 2 | native (3 files) | cut | 0 runs; reached only through experiments. | A real native experiment with a held-out result. |
| 3 | experiments | cut | 1 spec, 0 runs. | Running the existing spec shows a held-out gain over baseline. |
| 4 | closeout learning (+ `shared/lesson`) | freeze | 1 event, 0 applied. Keep `shared/lesson`: equip and closeout import it too. | 1 closeout lesson reaches `applied`. |
| 5 | observe + Stop hook | cut | It collects data, but it is mostly agent text, and nothing consumes it. | A fresh sample shows at least 50% genuine corrections, and at least 1 is attributed. |
| 6 | probation | cut | 0 items ever; 399 ignored nudges cost context. | 1 item enters probation from a genuine correction and is later promoted. |
| 7 | living rules | freeze | 0 committed rule blocks; 1 staged. Components 4 and 6 depend on it. | Any managed block is committed and later cited as having prevented an error. |
| 8 | equip lifecycle patch | keep | Real use; not part of the loop. | No `equip patch` call over 90 days. |
| 9 | `/dummyindex-evolve` skill | cut | 0 invocations in retained transcripts. | Any invocation that ends in `promote`. |

## Reproduce

Read-only scripts: `D:/temp/evolve_transcript_scan.py`, `D:/temp/evolve_nudge_detail.py`, `D:/temp/evolve_corr_classify.py` (run with `python -X utf8 -I`).
