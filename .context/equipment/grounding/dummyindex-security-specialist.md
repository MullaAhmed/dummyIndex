<!-- dummyindex:generated-grounding — do not edit -->

Claude Code and Codex skills that index any codebase into a navigable .context/ folder. Deterministic backbone (tree, symbols, graph, conventions) plus host-session LLM enrichment.

## Focus features
- `lesson` — Canonical cue/lesson/evidence/confidence record and its validation, used by the equip lesson library. (files: `dummyindex/context/shared/lesson/__init__.py`, `dummyindex/context/shared/lesson/enums.py`, `dummyindex/context/shared/lesson/models.py`)
- `equip` — Renders and evolves a project-tuned Claude Code toolkit (agents, specialists, hooks) and acts as a plugin manager, spanning `context/domains/equip/` (generate/plugins/lifecycle/wiring) and `cli/equip/`. (files: `dummyindex/__init__.py`, `dummyindex/context/__init__.py`, `dummyindex/context/analysis/__init__.py`)
- `extraction-pipeline` — The deterministic backbone: tree-sitter `pipeline/extract/` (per-language configs + resolver + io cache/git detection), `analysis/` Leiden clustering, and `export/` graph-to-JSON rendering. (files: `dummyindex/context/analysis/cluster.py`, `dummyindex/context/build/communities.py`, `dummyindex/context/export/__init__.py`)
- `index-lifecycle` — Build and refresh portable, scoped navigation while preserving authored context and explicit reconciliation. (files: `dummyindex/context/build/__init__.py`, `dummyindex/context/build/common.py`, `dummyindex/context/build/context_upgrade.py`)
- `install-surface` — The `installer/` package (args, install, uninstall, common) plus default-plugin enable/install, equipment refresh, and the managed Claude hook set it wires at install time. (files: `dummyindex/__main__.py`, `dummyindex/context/default_plugins.py`, `dummyindex/context/domains/equip/lifecycle/status.py`)

## Recorded risks
- `evidence` is required text only. It is not checked against any file. (`.context/features/lesson/concerns.md:3`)
- `confidence` and `edits` are validated, then dropped. No code reads them. (`.context/features/lesson/concerns.md:4`)
- Verdicts are author claims. No code measures them. (`.context/features/lesson/concerns.md:5`)
- Legacy reflections pass the check with `legacy_shape`. Library storage refuses them. (`.context/features/lesson/concerns.md:6`)
- Errors use `EvolveError`. The name stays after the removal of the evolve loop. (`.context/features/lesson/concerns.md:7`)
