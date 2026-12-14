# Preflight inventory — plan

confidence: INFERRED

## Bounded context

The domain answers one question before any write. What will dummyindex touch, and what must it leave alone? It answers as pure data. It owns three probes: a read-only census of `.claude/`, an ownership verdict on an existing `.context/`, and a git-clean check. It writes nothing and decides nothing. The `/dummyindex` session (Phase 0) and equip decide downstream.

All code lives under `dummyindex/context/domains/preflight/`:

- `inventory.py` holds the census and the git probe. `build_preflight_report` is the entry point (`inventory.py:29-63`).
- `models.py` holds two frozen, data-only dataclasses with `to_dict()` (`dummyindex/context/domains/preflight/models.py:15-63`).
- `ownership.py` holds the `.context/` ownership enum and the tolerant probe (`ownership.py:20-59`).
- `render.py` projects the report to markdown (`render.py:28-68`).
- `__init__.py` re-exports the public surface (`__init__.py:10-22`).

I/O sits only at the CLI boundary. `cli/preflight.py` resolves arguments, calls `build_preflight_report`, and prints markdown or JSON (`cli/preflight.py:18-38`). The dispatch table maps `ContextSubcommand.PREFLIGHT` to `preflight.run` (`cli/__init__.py:45,148`).

The feature also owns `equip/generate/adopt.py`, which consumes the report. It owns `context/usage/models.py` too. That file holds token-usage dataclasses and has no link to preflight behavior. It joined the feature through a clustering overlap and has three other owners.

## Patterns named

- **One read-only pass with private inspectors.** `build_preflight_report` resolves the root once. It calls four private census functions: `_inspect_settings` (`inventory.py:78`), `_list_rule_files` (`inventory.py:144`), `_list_agent_names` (`inventory.py:159`), and `_has_managed_block` (`inventory.py:166`). It also calls `context_ownership` and `_git_clean`. Then it builds one frozen `PreflightReport`. No inspector writes.
- **Report as pure data.** `render_preflight_md` and `PreflightReport.to_dict` are side-effect-free reads of the same frozen record. This follows the frozen-dataclass and hand-written `to_dict` convention (`conventions/coding-practices.md`). It keeps I/O at the boundary (`conventions/data-access.md`).
- **Tri-state collapse of ownership.** `_owned_flag` maps the enum to `context_owned` as `None`, `True`, or `False` (`inventory.py:66-75`). `git_clean` is the parallel `Optional[bool]` (`inventory.py:173-194`). `None` means nothing to own or cannot verify. It never means false.
- **Markers imported, never re-spelled.** `SENTINEL` and `CURRENT_CLAUDE_EVENTS` come from `context/hooks.py` (`inventory.py:17`). `REQUIREMENTS_SENTINEL` comes from `context/hooks_requirements.py` (`inventory.py:18`). `BEGIN_MARKER` comes from the bootstrap module (`inventory.py:19`). The ownership key `dummyindex_version` is the one local string (`ownership.py:17`). A change in what install writes reaches this domain unedited.
- **Tolerant probing that never raises.** An unreadable or malformed `meta.json` in a non-empty `.context/` reads as `FOREIGN` (`ownership.py:53-59`). `_inspect_settings` walks any hooks shape without a crash (`inventory.py:107-134`). `_git_clean` returns `None` on any git failure (`inventory.py:190-194`).

## Data model

- `SettingsState(exists, parseable, user_hook_events, dummyindex_hook_present)` is frozen. `parseable=False` means no valid JSON object, so dummyindex will not touch the file (`dummyindex/context/domains/preflight/models.py:15-30`).
- `PreflightReport` is frozen. Its collection fields are tuples. `context_exists` and `context_owned` carry defaults, so older direct constructions still work (`dummyindex/context/domains/preflight/models.py:33-63`).
- `ContextOwnership(str, Enum)` has three members (`ownership.py:20-25`). `ABSENT` means missing or empty. `OURS` means `meta.json` is a JSON object with `dummyindex_version`. `FOREIGN` means content without the marker, or an unreadable marker.

## Dependencies surfaced

**Consumes**, and must stay in lock-step with:

- `dummyindex.context.hooks`: `SENTINEL` and `CURRENT_CLAUDE_EVENTS` (`inventory.py:17`).
- `dummyindex.context.hooks_requirements`: `REQUIREMENTS_SENTINEL` (`inventory.py:18`).
- `dummyindex.context.output.bootstrap`: `BEGIN_MARKER` (`inventory.py:19`).
- `dummyindex.context.pipeline.io`: `is_git_repo`, which accepts a `.git` file for submodules and worktrees (`inventory.py:20,46`).

**Consumed by**, through `PreflightReport`:

- **equip adopt.** `resolve_coverage` reads `preflight.project_agents` through `_project_specs` (`adopt.py:62-117,131-146`). `adopt_existing` is the thin wrapper (`adopt.py:120-128`). The type import sits at `adopt.py:15`.
- **equip CLI.** `cli/equip/dispatch.py` builds the report and passes it on (`dummyindex/context/cli/equip/dispatch.py:333-341`).
- **equip refresh and reset.** `fresh.py` builds the report, then drops generated agent stems (`fresh.py:147-150`).
- **gc equipment.** `domains/gc/equipment.py` builds the report the same way (`equipment.py:37,130`).
- **equip catalog.** `catalog.py` imports the type only (`dummyindex/context/domains/equip/generate/catalog.py:27`).
- **The `/dummyindex` skill, Phase 0.** It runs `dummyindex context preflight <root>` before any write and honors the warnings (`dummyindex/skills/skill.md:104,199-234`). Preflight reports and never blocks.

## Decisions promoted

- **Read-only and additive.** The whole promise is to show what dummyindex will touch before it touches it. The `.context/` fields carry defaults, so older constructions keep working (`dummyindex/context/domains/preflight/models.py:45-49`).
- **Never raise.** A preflight that crashes cannot preflight. Unreadable ownership reads as `FOREIGN` (`ownership.py:53-59`). Odd hook shapes cause no crash (`inventory.py:112-120`). A git failure gives `None`.
- **Newer-schema tolerance.** A `.context/` from a newer dummyindex is still ours. The probe avoids the strict `read_meta` loader, which raises on a higher `schema_version` (`ownership.py:6-7`).
- **Required-setup hooks are neither user nor ours.** Install writes them next to the managed hooks. A user must not see them as user hooks. They also must not mark the managed hook as present (`inventory.py:121-123`).
- **Legacy sentinel scrub.** A sentinel under a non-current event reads as not installed. Install scrubs it and does not refresh it (`inventory.py:124-130`).
- **Git read-only safety.** `git status --porcelain` runs with `GIT_OPTIONAL_LOCKS=0`. A hook killed mid-query then cannot strand `index.lock`, also in a submodule (`inventory.py:173-189`).

## Open questions

- **Rule and agent glob asymmetry.** `_list_rule_files` globs `**/*.md`. `_list_agent_names` globs `*.md` (`inventory.py:25-26,149,163`). This may be intentional. Confirm it against the install layout. Code wins.
- **Hook-collision visibility.** The report lists `user_hook_events` as a leave-untouched line only (`render.py:46-52`). No warning fires when a user hook shares an event that dummyindex installs into. Decide whether the warning belongs here or in install.
