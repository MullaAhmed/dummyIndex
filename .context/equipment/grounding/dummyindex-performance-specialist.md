<!-- dummyindex:generated-grounding — do not edit -->

Claude Code and Codex skills that index any codebase into a navigable .context/ folder. Deterministic backbone (tree, symbols, graph, conventions) plus host-session LLM enrichment.

## Focus features
- `index-lifecycle` — Build and refresh portable, scoped navigation while preserving authored context and explicit reconciliation. (files: `dummyindex/context/build/__init__.py`, `dummyindex/context/build/common.py`, `dummyindex/context/build/conventions.py`)
- `evolution` — Learn from attributable outcomes, replay exact candidates and promote reviewed guidance with recoverable receipts. (files: `dummyindex/context/shared/errors.py`, `dummyindex/context/shared/guard.py`, `dummyindex/evolve/__init__.py`)
- `repo-tooling` — Cross-cutting repo plumbing with no single product domain: the release script, shared pytest fixtures/conftest, path helpers, the TS web fixture, the PowerShell statusline script, and the skill-doc/subcommand-help guard tests. (files: `.gitattributes`, `NOTICE`, `dummyindex/context/output/__init__.py`)
- `equip` — Renders and evolves a project-tuned Claude Code toolkit (agents, specialists, hooks) and acts as a plugin manager, spanning `context/domains/equip/` (generate/plugins/lifecycle/wiring) and `cli/equip/`. (files: `dummyindex/__init__.py`, `dummyindex/context/__init__.py`, `dummyindex/context/analysis/__init__.py`)
- `install-surface` — The `installer/` package (args, install, uninstall, common) plus default-plugin enable/install, equipment refresh, and the managed Claude hook set it wires at install time. (files: `dummyindex/__main__.py`, `dummyindex/context/default_plugins.py`, `dummyindex/context/domains/equip/lifecycle/status.py`)

## Recorded risks
- The external executor/evaluator is trusted to run the stated model, grade independently and reserve token/cost allowance first. Identity, coverage, controls and accounting are checked; provider billing is not. (`.context/features/evolution/concerns.md:3`)
- Timeouts and output overflow kill process trees. Polled output: short bursts can exceed receipt limit. (`.context/features/evolution/concerns.md:4`)
- Unsupported SQLite schemas fail without moving cursors. JSONL-only discovery misses Codex database rows. (`.context/features/evolution/concerns.md:5`)
- Scans stop at 20 s, reporting `complete: false`; retry resumes. (`.context/features/evolution/concerns.md:6`)
- Captured guidance bytes are a size proxy that breaks ties last. (`.context/features/evolution/concerns.md:7`)
