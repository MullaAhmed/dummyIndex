<!-- dummyindex:generated-grounding — do not edit -->

Claude Code and Codex skills that index any codebase into a navigable .context/ folder. Deterministic backbone (tree, symbols, graph, conventions) plus host-session LLM enrichment.

## Focus features
- `equip` — Renders and evolves a project-tuned Claude Code toolkit (agents, specialists, hooks) and acts as a plugin manager, spanning `context/domains/equip/` (generate/plugins/lifecycle/wiring) and `cli/equip/`. (files: `dummyindex/__init__.py`, `dummyindex/context/__init__.py`, `dummyindex/context/analysis/__init__.py`)
- `install-surface` — The `installer/` package (args, install, uninstall, common) plus default-plugin enable/install, equipment refresh, and the managed Claude hook set it wires at install time. (files: `dummyindex/__main__.py`, `dummyindex/context/default_plugins.py`, `dummyindex/context/domains/equip/lifecycle/status.py`)
- `tree-enrich` — Plans and applies LLM enrichment of `.context/tree.json` abstracts (EXTRACTED -> INFERRED), driving the `enrich` CLI and the broad end-to-end CLI test surface. (files: `dummyindex/context/cli/__init__.py`, `dummyindex/context/cli/enrich.py`, `dummyindex/context/domains/enrich.py`)
- `index-lifecycle` — Build and refresh portable, scoped navigation while preserving authored context and explicit reconciliation. (files: `dummyindex/context/build/__init__.py`, `dummyindex/context/build/common.py`, `dummyindex/context/build/conventions.py`)
- `session-memory` — The `context/domains/memory/` handoff store (now/recent/archive roll, breadcrumb, nudge, transcript parsing) together with the drift + reconcile-gate SessionStart signal it feeds. (files: `dummyindex/context/cli/memory.py`, `dummyindex/context/cli/plan_update.py`, `dummyindex/context/domains/memory/__init__.py`)

## Recorded risks
- `dummyindex/context/domains/equip/lifecycle/evolve.py:61-70`, `dummyindex/context/domains/equip/lifecycle/library.py:191-216`, `dummyindex/context/cli/equip/dispatch.py:607`, `dummyindex/context/cli/equip/dispatch.py:719` — body written before manifest persist. Manifest-write failure leaves body against old baseline; `status` reads it as user-owned. Inspect both files before retry; exact-once patch text may be stale. (`.context/features/equip/concerns.md:3`)
- `dummyindex/context/cli/equip/library_verbs.py:46-54` — `store_items` skips agents whose body file is missing, silently. Mid-store error returns 1, keeps earlier entries. (`.context/features/equip/concerns.md:4`)
- `dummyindex/context/domains/equip/generate/adapters.py:73-84` — pointer ownership uses decoded, newline-normalized text. Capability attribution hashes raw bytes (`dummyindex/context/domains/equip/identity.py:36-49`); compare like-for-like identities across checkouts. (`.context/features/equip/concerns.md:5`)
- Upstream text enters agent prompt verbatim; overlay only frames it. `warn:url` makes auto-adoption rare (`dummyindex/context/cli/equip/source.py:331-333`, `dummyindex/context/domains/equip/plugins/sourcing.py:156`). (`.context/features/equip/concerns.md:9`)
- skills.sh output format is assumed; parsing is lenient (`dummyindex/context/domains/equip/plugins/sources.py:337-361`). (`.context/features/equip/concerns.md:10`)
