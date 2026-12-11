<!-- dummyindex:generated-grounding — do not edit -->

Claude Code and Codex skills that index any codebase into a navigable .context/ folder. Deterministic backbone (tree, symbols, graph, conventions) plus host-session LLM enrichment.

## Focus features
- `lesson` — Canonical cue/lesson/evidence/confidence record: validation, learning-status enum, and conversion to evolve deltas. (files: `dummyindex/context/shared/lesson/__init__.py`, `dummyindex/context/shared/lesson/enums.py`, `dummyindex/context/shared/lesson/models.py`)
- `equip` — Renders and evolves a project-tuned Claude Code toolkit (agents, specialists, hooks) and acts as a plugin manager, spanning `context/domains/equip/` (generate/plugins/lifecycle/wiring) and `cli/equip/`. (files: `dummyindex/__init__.py`, `dummyindex/context/__init__.py`, `dummyindex/context/analysis/__init__.py`)
- `evolution` — Learn from attributable outcomes, replay exact candidates and promote reviewed guidance with recoverable receipts. (files: `dummyindex/context/shared/errors.py`, `dummyindex/context/shared/guard.py`, `dummyindex/evolve/__init__.py`)
- `extraction-pipeline` — The deterministic backbone: tree-sitter `pipeline/extract/` (per-language configs + resolver + io cache/git detection), `analysis/` Leiden clustering, and `export/` graph-to-JSON rendering. (files: `dummyindex/context/analysis/cluster.py`, `dummyindex/context/build/communities.py`, `dummyindex/context/export/__init__.py`)
- `observe` — Keyed ledger of corrections and exposures, scanned for injection markers, feeding evolve evidence and probation. (files: `dummyindex/evolve/observe/__init__.py`, `dummyindex/evolve/observe/attribution.py`, `dummyindex/evolve/observe/enums.py`)

## Recorded risks
- `evidence` is required text only. It is not checked against any file. Learning (`.context/features/lesson/concerns.md:3`)
- `confidence` and `edits` are validated, then dropped. Only `cue` and `lesson` (`.context/features/lesson/concerns.md:5`)
- Verdicts are author claims. No code measures them. (`.context/features/lesson/concerns.md:7`)
- Legacy reflections still pass learning with a warning. Library storage refuses them. (`.context/features/lesson/concerns.md:8`)
- Owner text is the source of truth. Rule IDs and hashes guard the merge; a (`.context/features/lesson/concerns.md:9`)
