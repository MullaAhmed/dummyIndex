<!-- dummyindex:generated-grounding — do not edit -->

Claude Code and Codex skills that index any codebase into a navigable .context/ folder. Deterministic backbone (tree, symbols, graph, conventions) plus host-session LLM enrichment.

## Focus features
- `equip` — Renders and evolves a project-tuned Claude Code toolkit (agents, specialists, hooks) and acts as a plugin manager, spanning `context/domains/equip/` (generate/plugins/lifecycle/wiring) and `cli/equip/`. (files: `dummyindex/__init__.py`, `dummyindex/context/__init__.py`, `dummyindex/context/analysis/__init__.py`)
- `index-lifecycle` — Build and refresh portable, scoped navigation while preserving authored context and explicit reconciliation. (files: `dummyindex/context/build/__init__.py`, `dummyindex/context/build/common.py`, `dummyindex/context/build/context_upgrade.py`)
- `install-surface` — The `installer/` package (args, install, uninstall, common) plus default-plugin enable/install, equipment refresh, and the managed Claude hook set it wires at install time. (files: `dummyindex/__main__.py`, `dummyindex/context/default_plugins.py`, `dummyindex/context/domains/equip/lifecycle/status.py`)
- `tree-enrich` — Plans and applies LLM enrichment of `.context/tree.json` abstracts (EXTRACTED -> INFERRED), driving the `enrich` CLI and the broad end-to-end CLI test surface. (files: `dummyindex/context/cli/__init__.py`, `dummyindex/context/cli/enrich.py`, `dummyindex/context/domains/enrich.py`)
- `feature-taxonomy` — The `context/domains/features/` domain that builds, validates, places and renders per-feature `.context/features/<id>/` docs and indexes, plus the bundled HTML graph viewer shipped beside `features/graph.json`. (files: `dummyindex/context/domains/features/__init__.py`, `dummyindex/context/domains/features/builder.py`, `dummyindex/context/domains/features/communities.py`)

## Recorded risks
- `dummyindex/context/domains/equip/lifecycle/evolve.py:59-67`, `dummyindex/context/domains/equip/lifecycle/library.py:191-216`, `dummyindex/context/cli/equip/dispatch.py:624`, `dummyindex/context/cli/equip/dispatch.py:739` — the body is written before the manifest persists. A manifest-write failure leaves the body against the old baseline, and `status` reads it as user-owned. Inspect both files before retry. Exact-once patch text may be stale. (`.context/features/equip/concerns.md:3`)
- `dummyindex/context/cli/equip/library_verbs.py:35-56` — `store_items` silently skips agents whose body file is missing. A mid-store error returns 1 and keeps earlier entries. (`.context/features/equip/concerns.md:4`)
- `dummyindex/context/domains/equip/generate/adapters.py:117-120`, `dummyindex/context/domains/equip/generate/adapters.py:131-167` — a pointer counts as pristine when its skeleton matches. A hand-edited description is replaced on the next write. (`.context/features/equip/concerns.md:5`)
- Upstream text enters the agent prompt verbatim. The overlay only frames it. `warn:url` makes auto-adoption rare (`dummyindex/context/cli/equip/source.py:327-333`, `dummyindex/context/domains/equip/plugins/sourcing.py:156`). (`.context/features/equip/concerns.md:9`)
- `--dry-run --source` still calls GitHub and skills.sh. Read-only means no writes, not offline (`dummyindex/context/cli/equip/source.py:274-357`). (`.context/features/equip/concerns.md:10`)
