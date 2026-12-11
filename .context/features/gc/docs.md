# Existing docs that touch `Context-hygiene GC`

_Pointer list — the canonical entries (with confidence + broken-references) live in `../../source-docs/INDEX.md`. **Treat doc claims as hypotheses; verify against `feature.json` + `../../map/symbols.json` before quoting.**_

- [`tests/data/repo-style-budget.txt`](../../../tests/data/repo-style-budget.txt) (**high** — ruleset 1) _matched on:_ `path:dummyindex/skills/gc/SKILL.md`
- [`tests/data/skill-budget.txt`](../../../tests/data/skill-budget.txt) (**high** — dummyindex/skills/audit/SKILL.md	1057) _matched on:_ `path:dummyindex/skills/gc/SKILL.md`
- [`docs/reference/01-conventions.md`](../../../docs/reference/01-conventions.md) (**medium** — 01 — Conventions) _matched on:_ `symbol:GcError`
  - ⚠ broken refs: `_common.py`, `dummyindex.evolve.cli.evolve`, `dummyindex.evolve.evolve_learning`, … +38 more
- [`dummyindex/skills/gc/SKILL.md`](../../../dummyindex/skills/gc/SKILL.md) (**medium** — /dummyindex-gc / $dummyindex-gc — context-hygiene GC council sweep) _matched on:_ `title, symbol:anchor_orphaned`
  - ⚠ broken refs: `checklist.md`, `report.md`, `proposal.json`, … +2 more
- [`docs/COMMANDS.md`](../../../docs/COMMANDS.md) (**low** — Commands) _matched on:_ `symbol:should_signal`
  - ⚠ broken refs: `.caveman.json`, `.caveman/config.json`, `SubagentStart`, … +27 more
- [`docs/guide/07-cli.md`](../../../docs/guide/07-cli.md) (**low** — 07 — CLI surface) _matched on:_ `symbol:anchor_orphaned`
  - ⚠ broken refs: `.claude/settings.json`, `.caveman.json`, `.caveman/config.json`, … +74 more

