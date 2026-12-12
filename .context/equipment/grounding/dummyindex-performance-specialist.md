<!-- dummyindex:generated-grounding — do not edit -->

Claude Code and Codex skills that index any codebase into a navigable .context/ folder. Deterministic backbone (tree, symbols, graph, conventions) plus host-session LLM enrichment.

## Focus features
- `index-lifecycle` — Build and refresh portable, scoped navigation while preserving authored context and explicit reconciliation. (files: `dummyindex/context/build/__init__.py`, `dummyindex/context/build/common.py`, `dummyindex/context/build/context_upgrade.py`)
- `doc-budget` — Word-count ratchet for authored .context docs and packaged skills, enforced by context check --budget. (files: `dummyindex/context/cli/restyle.py`, `dummyindex/context/domains/docbudget/__init__.py`, `dummyindex/context/domains/docbudget/constants.py`)
- `toolkit-facade` — GUI-facing facade that lists, installs and edits MCP servers, skills and plugins per scope, behind the toolkit CLI verbs. (files: `dummyindex/context/cli/toolkit.py`, `dummyindex/context/domains/toolkit/__init__.py`, `dummyindex/context/domains/toolkit/bundle.py`)
- `equip` — Renders and evolves a project-tuned Claude Code toolkit (agents, specialists, hooks) and acts as a plugin manager, spanning `context/domains/equip/` (generate/plugins/lifecycle/wiring) and `cli/equip/`. (files: `dummyindex/__init__.py`, `dummyindex/context/__init__.py`, `dummyindex/context/analysis/__init__.py`)
- `install-surface` — The `installer/` package (args, install, uninstall, common) plus default-plugin enable/install, equipment refresh, and the managed Claude hook set it wires at install time. (files: `dummyindex/__main__.py`, `dummyindex/context/default_plugins.py`, `dummyindex/context/domains/equip/lifecycle/status.py`)

## Recorded risks
- The first-verify gate passes when any one core doc changed (`reconcile.py:689`). A small edit can prove a large source change. (`.context/features/index-lifecycle/concerns.md:3`)
- A verify clears the acks of its feature (`reconcile.py:590`). Their reasons go with them unless a commit holds them. (`.context/features/index-lifecycle/concerns.md:4`)
- A crashed upgrade leaves its lock. A second run reclaims it after 600 seconds (`context_upgrade.py:340`). A heartbeat touches the lock of a live run, so a slow upgrade does not run twice (`context_upgrade.py:310-326`). (`.context/features/index-lifecycle/concerns.md:5`)
- `rebuild --changed` leaves a stale stamp for `context upgrade` (`incremental.py:153`). Without the SessionStart hook the stamp stays old. (`.context/features/index-lifecycle/concerns.md:6`)
- `source-stale` labels request review (`navigation_refresh.py:154`). Coverage does not prove a parser read every construct. (`.context/features/index-lifecycle/concerns.md:7`)
