# Architecture audit: coupling and removal blast radius (`evolve-keep-or-cut`)

**Conclusion.** Removal is cheap in code: only 3 lazy imports reach `dummyindex/evolve`, all in `context/cli/__init__.py`, and 2 of them are already injectable callbacks.
Cut all removes about 8,700 product lines and 5,600 test lines; its real costs are installed skill folders that nothing would delete, 4 skill docs, and 7 outside test files (3,175 lines) that import evolve at module level.
Recommendation: **C (slim)**. Delete native, experiments, probation, observe and evidence (about 5,000 `.py` lines); keep closeout learning and the gated loop (about 3,000 lines).

All line deltas and test impacts are static estimates. No tests ran (forbidden by the brief).

## Sizes

- `dummyindex/evolve/**/*.py`: 8,177 lines in 31 files.
- `dummyindex/skills/evolve/*.md`: 401 lines in 4 files.
- `tests/evolve`: 5,454 lines in 15 files.
- `context/shared/lesson`: 251 lines. It survives every cut.

| # | Component | `.py` lines |
|---|---|---|
| 1 | loop core (`evolve`, `evolve_gate`, `evolve_promotion`, `evidence`, `cli/evolve`) | 3,005 |
| 2 | native | 854 |
| 3 | experiments | 753 |
| 4 | closeout learning (`evolve_learning`) | 511 |
| 5 | observe | 1,341 |
| 6 | probation, with `cli/evolve_probation` | 1,543 |
| 7 | living rules | 168 |
| 8 | equip lifecycle `evolve.py` | 68 (not part of `dummyindex/evolve`) |
| 9 | skill | 401 (`.md`) |

## Dependency table

| Component | Inbound | Outbound | Non-Python wiring |
|---|---|---|---|
| 1 loop core | `context/cli/__init__.py:90`; learning, native, experiments, probation | `build.reconcile`, `gc.constants`, `usage.transcripts`, `config`, `memory.miner.scope`, equip (`evolve_gate.py:233-239`), `proposals.closeout`, shared | `.context/gc/evolution.jsonl`, `gc/evolve/`, `gc/evidence.json` |
| 2 native | `evolve_experiments.py:372` only | `export.storage`, shared | `native-protocol.md` |
| 3 experiments | `cli/evolve.py:171,190`; native | shared | `replay-protocol.md` |
| 4 closeout learning | `context/cli/__init__.py:99` (injected into `build` and `gc`); probation; `cli/evolve` | `proposals.{closeout,errors,retirement}`, shared, `shared.lesson` | `build`, `gc`, `audit` skills; `.context/gc/learning/` |
| `shared/lesson` | equip `library.py:19`; `proposals/closeout.py:12,157`; evolve | shared only | `learning_reflection` manifest key |
| 5 observe | `evidence.py:39`; probation; `cli/evolve_probation` | `config`, `memory.miner`, shared | async Stop hook (`hooks.py:215-226`); `~/.dummyindex/evidence.key`; `.context/cache/evolution/` |
| 6 probation | `context/cli/__init__.py:110`; `evolve_learning.py:245,359` (chat events only) | learning, living rules, observe, shared | SessionStart block via `memory session-start`; `probation-protocol.md` |
| 7 living rules | learning, probation, `evolve.py:505`, experiments, `cli/evolve` | shared | `<!-- dummyindex:rule -->` blocks in convention docs |
| 8 equip lifecycle | equip package, `equip patch` | equip and shared only | equip manifest |
| 9 skill | `skills/__init__.py:14`, `pyproject.toml:116`, `legacy_fingerprints.py:181` | CLI verbs | installed `dummyindex-evolve` folders |

Layering holds. `context` reaches `evolve` only through the 3 lazy imports that C1 allows (`.context/proposals/split-context-evolve-shared/spec.md:53-61`). `shared` imports nothing above it. This rests on a static AST scan of `dummyindex/`, `tests/` and `scripts/`.

## Findings

- `dummyindex/skills/__init__.py:L5-L15` — **high** — Dropping `evolve` from `SIBLING_SKILLS` orphans every installed `dummyindex-evolve` folder. — `uninstall.py:131,160` and `install/family_write.py:38` visit only listed labels, and I found no retired-family list. `~/.claude/skills/dummyindex-evolve` exists on this machine. — Add a retired-sibling list that calls `ownership.remove_family` on install and uninstall. Keep the fingerprint at `legacy_fingerprints.py:181-188`, which proves ownership of pre-manifest installs. — `status: open`
- `dummyindex/context/cli/__init__.py:L95-L106` — **high** — Deleting the package but keeping `_closeout_learning` breaks every closeout. — The broad `except` turns the `ImportError` into `learning: failed`, and `closeout.py:34-36` maps that to exit 1. — Delete the callback and its two `functools.partial` registrations (L156, L160). `after_closeout=None` then gives `learning: none` and exit 0. — `status: open`
- `tests/context/domains/test_closeout.py:L30-L36` — **high** — Cut A breaks collection of 7 whole test files outside `tests/evolve`. — Module-level evolve imports exist in `test_closeout.py`, `test_closeout_draft.py`, `gc/test_delete.py`, `test_build_loop.py`, `memory/test_memory_cli.py`, `cli/test_closeout_exit_codes.py` and `shared/test_lesson.py` (3,175 lines). — Edit them in the same commit as the cut. — `status: open`
- `tests/test_import_boundaries.py:L103-L108` — **medium** — The boundary test hard-codes the evolve wiring. — `ROOT_PAIRS` has a stale check (L587-594), a real-tree test requires evolve edges (L792-812), and the layout rule expects an `evolve` directory (L117). — Edit in the same commit. — `status: open`
- `dummyindex/context/domains/proposals/closeout.py:L154-L162` — **medium** — After cut A, `learning_reflection` is still validated and then silently dropped. — `audit/SKILL.md:42-66`, `audit/closeout.md`, `build/SKILL.md:180` and `gc/SKILL.md:78` still instruct it. — Edit the 4 docs. Keep accepting the key so old manifests still close. — `status: open`
- `dummyindex/context/domains/equip/lifecycle/library.py:L18-L46` — **medium** — Parts that look like evolve code must survive a cut. — `shared/lesson` serves equip and closeout. `EvolveError` and `project_lock` serve closeout, gc delete and the build loop, and `buildloop/checklist.py:350-372` matches the string `another evolve writer`. — none (keep; do not rename during the cut). — `status: open`
- `dummyindex/evolve/evolve_learning.py:L243-L257` — **medium** — Removing probation can promote queued chat events into committed conventions. — Only the `chat:` branches (also L356-L385) stop that path, and event records live in `.context/gc/learning/` for chat and non-chat alike (L26-L48). — Replace the branches with a guard that marks `chat:` events `ignored`. — `status: open`
- `dummyindex/evolve/evolve_learning.py:L20` — **medium** — Closeout learning pulls in all of observe for a 4-line `digest` function. — Chain: `evolve_learning` → `evidence.digest` (L50-L53) → `evidence.py:39` → `observe`. The only other survivor edge is the harvest block at `evolve.py:504-516`. — Move `digest`, delete the harvest block, then delete `evidence.py` and `observe/`. — `status: open`
- `dummyindex/evolve/evolve_experiments.py:L372` — **info** — Native plus experiments is a leaf cluster. — Its only external entry is `cli/evolve.py:171,190`. It is 1,607 `.py` lines, 199 `.md` lines and 999 test lines. `evolve_native_snapshot.py:29-32` lists the file names, and they leave together. — Cut. — `status: open`
- `dummyindex/evolve/evolve_gate.py:L233-L239` — **info** — Equip lifecycle `evolve.py` is a separate mechanism. — The edge is one-way (gate → equip). The equip patch code imports nothing from `dummyindex.evolve`. — none (keep). — `status: open`
- `dummyindex/context/hooks.py:L215-L226` — **low** — Removing the Stop observer heals itself only for project-local hooks. — `context_upgrade.py:526-536` refreshes only when a local install exists. A global entry stays until `context hooks install --scope global` runs again; whether `dummyindex install` does that is `unverified`. The stale command is harmless (`>/dev/null 2>&1 || true`, `exit 0`). — Note it in the update skill. — `status: open`
- `dummyindex/context/build/upgrade.py:L311-L318` — **info** — A migration seam for `.context/` data already exists, but none for skills. — `RetiredPath` handles files and directories and backs up files it cannot prove generated. — Retire `cache/evolution` and `cache/evidence-sources.json` only. Leave committed history (`gc/evolution.jsonl`, `gc/evolve/`, `gc/learning/`, `gc/evidence*`). — `status: open`
- `dummyindex/evolve/observe/keys.py:L56-L65` — **low** — A kill switch exists but covers only part of the subsystem. — `DUMMYINDEX_EVOLUTION=off` gates evidence import (`evidence.py:372`), exposure recording (`attribution.py:388`) and the probation verbs. It does not gate closeout learning. I found no check in `probation/render.py` or `probation/sync.py`. — Do not treat it as a freeze. — `status: open`
- `.context/gc/evolution.jsonl:L1` — **info** — This repo shows almost no realized loop activity. — The history has 1 event (a harvest). The 1 learning event is stuck at `prepared`. Conventions hold 0 managed rules. `evolve evidence` appears in none of the 4 project and user settings files, and `.context/cache/evolution/` is absent. The cause is `unverified`. — none (input for the value auditors). — `status: open`

## What stays in user repos after an upgrade

- **Hook:** the Stop observer, until a hook refresh (see above).
- **Skill folders:** `dummyindex-evolve` under `.claude/skills` and `.agents/skills`, unless the installer learns to retire them.
- **Committed data:** `.context/gc/{evolution.jsonl, evolve/, learning/, evidence.json, evidence/}` and any managed rule blocks. All are inert without the code. Rule text still reads as normal prose.
- **Local data:** `.context/cache/evolution/`, `cache/evidence-sources.json`, `~/.dummyindex/evidence.key`.
- **Curated docs:** `.context/features/{evolution,observe,probation}` (4 `.md` each). Remove them with the CLI, not by hand. `lesson` stays.
- **`dummyindex-update`:** needs the skill retirement, the 2 `RetiredPath` entries and one line about global hooks.

## Cut options

| | A: cut all | B: freeze | C: slim (recommended) |
|---|---|---|---|
| Product lines deleted | ~8,700 (8,177 py, 401 md, ~150 wiring) | ~110 wiring | ~5,400 (5,027 py, 244 md, ~140 edits) |
| Product files deleted | 35 | 0 | 26 |
| Product and doc files edited | ~17 | ~14 | ~11 |
| Test files deleted | 16 (5,614 lines) | 0–2 (0–808 lines) | 9 (3,690 lines) |
| Test files edited | 9 (~560 lines) + new retirement test | 5–7 (~350 lines) | ~6 (~250 lines + `test_evolve_learning.py`, extent `unverified`) |
| Effort | 1.5–2 days | 0.5–1 day | 1.5–2.5 days |
| Risk | medium: skill orphans, closeout exit code | low to medium | medium: edits inside surviving code |
| Reversibility | `git revert`; user history untouched; skill reinstalls | highest | `git revert`; same as A |

### A: cut all

1. Delete `dummyindex/evolve/`, `skills/evolve/`, `tests/evolve/` and `test_closeout_exit_codes.py`.
2. Unwire `cli/__init__.py`, `hooks.py`, `help.py:682-743`, `enums.py:160`, `output/instructions.py:119`, `skills/__init__.py`, `pyproject.toml:116`.
3. Add skill retirement and the `RetiredPath` entries.
4. Edit the 4 skill docs, `docs/guide/07-cli.md:899-936`, `docs/guide/closeout.md:134`, `docs/reference/01-conventions.md`.
5. Edit the 7 outside test files plus `test_hooks.py:1435-1550`, `test_import_boundaries.py` and `test_install_ownership.py:85`.

Optional later: remove the dead `after_closeout` and `session_block` seams (~65 lines).

### B: freeze (keep code, remove hook, skill and CLI)

- The brief's three removals are not enough. The closeout callback and the SessionStart probation block are also entry points.
- If they stay wired without the CLI verb, closeouts queue learning events that nothing can process. Unwire all five.
- `tests/evolve/cli` (808 lines) calls `dispatch(["evolve", ...])`. Repoint it to `evolve.cli.evolve.run` or delete it.
- The boundary test still needs edits (`ROOT_PAIRS` stale check, real-tree edge test).
- About 8,000 unreachable lines and about 4,600 test lines stay in maintenance and CI. Skill retirement is still required.

### C: slim

- **Keep:** `evolve_learning.py`, `evolve.py`, `evolve_gate.py`, `evolve_promotion.py`, `living_rules.py`, `cli/evolve.py`, `skills/evolve/SKILL.md` (about 3,000 `.py` lines after edits).
- **Delete:** `evolve_native*.py` (3), `evolve_experiments.py`, `probation/` (9), `cli/evolve_probation.py`, `observe/` (8), `evidence.py`, and the native, replay and probation protocol docs.
- **Delete tests:** native, experiments, probation (2), observe (3), evidence and probation CLI.
- **Order:** (1) native and experiments, which is independent; (2) probation, with the `chat:` guard and the SessionStart block; (3) move `digest`, then delete observe, evidence and the Stop hook. Each step can ship alone.

## Verdicts (coupling view only; user value is not assessed here)

| Component | Verdict | Reason | Evidence that would flip it |
|---|---|---|---|
| 1 loop core | **keep**, except `evidence.py` (**cut**) | Closeout learning needs the gate, promotion and history | No promoted change in any user's `evolution.jsonl`, which would favor A |
| 2 native | **cut** | Leaf; one lazy inbound edge | Run directories from real users that show native experiments |
| 3 experiments | **cut** | Leaf; 2 CLI verbs | A real consumer of `utility` or `experiment` results |
| 4 closeout learning | **keep** | The only learning path wired into spine commands (`build`, `gc`) | Learning events that all end `no_entry`, `pending` or `prepared` across repos |
| 5 observe | **cut** | Consumers are probation and harvest only | Local ledgers whose corrections led to adopted rules |
| 6 probation | **cut** | Chat-only path; costs a SessionStart block | Promoted probation rules that users kept |
| 7 living rules | **keep** | Write seam for closeout learning and its rule markers | Component 4 is cut |
| 8 equip lifecycle | **keep** | Different mechanism, used by `equip patch` | None within this question |
| 9 skill | **keep, trimmed** | `build` and `gc` need `evolve learning` | Component 4 is cut |
