# Install surface

`confidence: CONFIRMED`

`dummyindex install` prepares the workflow family and, unless `--skill-only` is set, initializes the repository. Scope is `user` or `project`. Platform is `claude`, `agents`, or `both`.

## One workflow source

AUTO prepares the complete family under `.agents/skills/dummyindex*/`, even when only Claude is selected. Claude uses relative directory links where available. Otherwise each Claude family holds a `SKILL.md` reference to the canonical file, and companions resolve relative to it. `--link` requires successful linking. `--copy` writes full copies. Selecting agents alone writes no Claude skills, hooks, or plugins.

## Ownership and updates

Each real family has `.dummyindex-files.json`: per-file stock hashes, layout, desired skill source digest, package source digest, and completion state.
Owned families ship root Markdown companions. Edits stay under per-file rules (`dummyindex/context/installer/install/family_write.py:47-53`, `tests/test_install_ownership.py:73-111`).
A version stamp is a hint, never permission to overwrite files.
Preparation refreshes absent files, exact current files, and files matching a stock baseline. Edited files and unknown companions stay with the old baseline.
Installation exits nonzero after safe work if required families stay incomplete. It never creates native aliases to missing canonical entries.

Legacy official 0.36.0 content is recognized by bounded fingerprints in `dummyindex/context/installer/legacy_fingerprints.py`. Other legacy content stays. Converting a real family to a shared reference or link requires every file proven unchanged and no unknown paths.
Newer or unparseable stamps need `--force-downgrade`, which never overrides ownership checks. Uninstall and dedupe remove only unchanged owned files or native links. Edited and unknown survivors stay.

Install, uninstall, and the dangling-link sweep also remove retired skill families (`dummyindex/skills/__init__.py:17`, `dummyindex/context/installer/install/orchestrate.py:285-300`, `dummyindex/context/installer/uninstall.py:133`, `dummyindex/context/installer/link/sweep.py:36`, `tests/test_install_retired_skills.py:50-112`).

`dummyindex check --versions` distinguishes version drift from source and content drift. The update skill pins an immutable commit, then checks CLI, workflow, and source identity.

## Project integration

Shipped shell scripts use LF line endings.

`dummyindex/context/installer/install/project_init.py` preserves a curated index while refreshing derived maps. Claude-selected initialization wires managed hooks and plugins. Agents-selected initialization writes managed host guidance. Every initialization then runs one best-effort upgrade step. It refreshes maps, backfills config, and syncs equipment and adapters, honoring generated-body ownership (`dummyindex/context/installer/install/project_init.py:117`, `dummyindex/context/installer/install/project_init.py:167-169`, `dummyindex/context/installer/install/project_init.py:189-216`). Refresh keeps upstream-sourced items (`dummyindex/context/domains/equip/lifecycle/status.py:250-254`). Refresh and uninstall keep an item whose path leaves the equipment roots. Reset refuses it (`dummyindex/context/domains/equip/lifecycle/status.py:231-235`, `dummyindex/context/domains/equip/lifecycle/status.py:331-335`, `dummyindex/context/domains/equip/lifecycle/status.py:381-384`).
Managed PreToolUse hooks match `Write|Edit|MultiEdit|Agent|Task|SendMessage` (`dummyindex/context/hooks.py:234-254`).
`Agent`, `Task`, and `SendMessage` get a warn-only language hint.
Re-install refreshes older matchers by sentinel and drops retired managed hooks. Hook install also writes the required-setup hooks, and uninstall removes them (`dummyindex/context/hooks.py:505-512`, `dummyindex/context/hooks.py:639-641`). A user-scope Claude install writes them to user settings (`dummyindex/context/installer/install/orchestrate.py:326`, `dummyindex/context/installer/install/orchestrate.py:398-420`).

Default plugin wiring runs only for Claude selections (`dummyindex/context/installer/install/project_init.py:110-116`, `dummyindex/context/installer/install/project_init.py:160-166`). Reviewed defaults are `superpowers`, `caveman`, `i-have-adhd`, and `ponytail` (`dummyindex/context/default_plugins.py:140-182`).
Wiring calls `ensure_caveman_manual` when `caveman@caveman` is not disabled (`dummyindex/context/default_plugins.py:312-324`, `dummyindex/context/default_plugins.py:499-503`). It writes `.caveman.json` as `{"defaultMode": "manual"}` unless a caveman config exists or the root is the user home. `CAVEMAN_DEFAULT_MODE` overrides it (`dummyindex/skills/skill.md:32`).

