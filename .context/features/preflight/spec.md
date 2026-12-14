# Preflight inventory — spec

confidence: INFERRED

## Intent

The domain takes a read-only census of the existing Claude Code setup before dummyindex writes. The running `/dummyindex` session then shows what it will touch and what it will leave alone. The domain also refuses to claim a setup that it does not understand. It writes nothing. It reads `.claude/`, probes `.context/` ownership, and queries git (`inventory.py:1-8`). Its second job feeds equip. The project agents that it lists drive specialist adoption (`adopt.py:1-8`).

The domain answers three questions:

- Which `.claude/` artifacts exist, and which carry dummyindex markers.
- Whether an existing `.context/` belongs to dummyindex or to a foreign tool.
- Whether the working tree is clean enough for git-reversible writes.

## User-visible behavior

`dummyindex context preflight [path] [--root DIR] [--json]` runs the domain (`cli/preflight.py:18-38`). It prints markdown by default and JSON with `--json`. An unknown flag prints `error: unknown argument(s)` to stderr and exits 2 (`cli/preflight.py:27-29`). The markdown report has four sections (`render.py:28-68`):

- **Will write / manage**: `.context/**`, `.claude/CLAUDE.md` (managed block only), and `.claude/settings.json` (additive dummyindex hooks on five events) (`render.py:12-25,71-76`). A foreign `.context/` swaps the first line for a WITHHELD notice.
- **Will leave untouched**: rule files, project agents, user hooks, and every source file and prose doc (`render.py:41-54`). Lists stop after 8 items and add `+N more` (`render.py:116-120`).
- **Warnings**, only when the list is not empty (`render.py:56-60,79-107`). The cases are a foreign `.context/`, an unparseable `settings.json`, a dirty tree, an unknown git state, and no git repo.
- **State**: one line each for `.context`, `CLAUDE.md`, `settings.json`, and git (`render.py:62-66,123-157`).

The JSON form is `report.to_dict()` (`dummyindex/context/domains/preflight/models.py:51-63`). It nests `SettingsState.to_dict()` (`dummyindex/context/domains/preflight/models.py:24-30`).

## Contracts

The domain package re-exports the public surface (`__init__.py:10-22`):

- `build_preflight_report(project_root: Path) -> PreflightReport` (`inventory.py:29-63`) is the entry point. It inspects `settings.json`, rules, agents, `CLAUDE.md`, git state, and `.context/` ownership.
- `render_preflight_md(report: PreflightReport) -> str` (`render.py:28-68`) returns the markdown summary.
- `context_ownership(context_dir: Path) -> ContextOwnership` (`ownership.py:28-42`) returns `ABSENT`, `OURS`, or `FOREIGN` (`ownership.py:20-25`). It never raises (`ownership.py:34`).
- `PreflightReport` (`dummyindex/context/domains/preflight/models.py:33-63`) is a frozen dataclass. Its fields cover the root, git state, settings, rule files, project agents, `CLAUDE.md`, and `.context/` state.
- `SettingsState` (`dummyindex/context/domains/preflight/models.py:15-30`) has `exists`, `parseable`, `user_hook_events`, and `dummyindex_hook_present`.

Equip uses two functions that read `preflight.project_agents`:

- `resolve_coverage(*, preflight, proposal_capabilities=(), forced_capabilities=(), templated_capabilities=frozenset(), stack_frontend=True) -> Coverage` (`adopt.py:62-117`) splits capabilities into generate and adopt. With `stack_frontend=False` it skips FRONTEND templates and FRONTEND registry adoption. Project agents bypass that gate (`adopt.py:99-111`).
- `adopt_existing(*, preflight, needed)` (`adopt.py:120-128`) is the back-compat wrapper. It adopts only and uses no templates.

`context_owned` is `None` for an absent or empty `.context/`, `True` for `OURS`, and `False` for `FOREIGN` (`inventory.py:66-75`). `git_clean` is `None` when the repo is not git or git fails (`inventory.py:173-194`).

Hook classification follows three rules (`inventory.py:104-141`):

- An event joins `user_hook_events` when one command holds no dummyindex marker.
- A command with `REQUIREMENTS_SENTINEL` is neither a user hook nor the managed hook. The required-setup gate and upgrade hooks carry it (`inventory.py:121-123`).
- `dummyindex_hook_present` is true only when `SENTINEL` sits under a current Claude event (`inventory.py:124-130`).

## Examples

- **Empty repo.** No `.claude/`, no `.context/`, and a clean tree. Each State line reads absent or clean. No warning appears.
- **Foreign `.context/`.** It has content but no `meta.json` with `dummyindex_version`. The probe returns `FOREIGN` (`ownership.py:42`). The managed line becomes WITHHELD and a warning advises a move (`render.py:81-88`).
- **Newer-schema `.context/`.** A higher `schema_version` still reads `OURS`. The probe skips the strict `read_meta` loader (`ownership.py:6-7`).
- **Mixed hooks.** The inventory tolerates nulls, non-string commands, and non-list values without a crash (`inventory.py:112-120`). A legacy sentinel under a non-current event does not count as installed.
- **Required-setup hooks only.** After `install_requirements_hooks`, `user_hook_events` is empty and `dummyindex_hook_present` is false (`test_preflight.py:120-127`).
- **Submodule or worktree.** `is_git_repo` accepts a `.git` file (`inventory.py:46`). `_git_clean` sets `GIT_OPTIONAL_LOCKS=0`, so a killed hook does not strand `index.lock` (`inventory.py:182-189`).
