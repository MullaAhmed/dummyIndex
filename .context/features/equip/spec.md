# Project equipment toolkit — spec

`confidence: INFERRED`

## Intent

Prepare identical capabilities for every host. Keep user ownership across generation, refresh and learning. Registry: `.context/equipment.json`. Bodies: `.context/equipment/<name>.md`. Native discovery files reference bodies, not another implementation.

## Behavior

- `dummyindex context equip apply` prepares implementer, tester, reviewer and verify. On a non-generic stack it adds security, performance and docs specialists (`dummyindex/context/domains/equip/generate/catalog.py:136-160`, `dummyindex/context/domains/equip/generate/specialists.py:39-48`).
- Database and search specialists need stack evidence, a proposal or an explicit ask. Evidence comes from manifest tokens and file patterns. Apply names a specialist without evidence (`dummyindex/context/domains/equip/generate/detect.py:261-282`, `dummyindex/context/cli/equip/dispatch.py:406-410`).
- Frontend, api, migration and ci specialists need a stack signal, a proposal or an explicit ask (`dummyindex/context/domains/equip/generate/catalog.py:64-93`). `--for-proposal` adds grounding.
- Default platform `agents` creates no Claude setup. `--platform claude` or `both` adds thin discovery pointers and a formatter hook (`dummyindex/context/cli/equip/dispatch.py:184-191`). Each pointer copies its body description (`dummyindex/context/domains/equip/generate/adapters.py:69-114`).
- `apply --lesson-file F` and `patch --lesson-file F` store agent bodies with validated lessons in the specialist library. `apply` stores only after a successful write (`dummyindex/context/cli/equip/dispatch.py:223-224`). `equip reuse CAPABILITY_ID [--force]` restores a stored body. A locally edited target needs `--force`. Reuse reports `needs-reverify` when the body or a grounding file changed.
- `--dry-run` previews capabilities, native adapter actions and hook intent without writing. Bare `equip` is a usage error. Verbless `equip --dry-run` stays read-only (`dummyindex/context/cli/equip/dispatch.py:111-123`). `add-specialist` and `--specialist` keep ordering and lifecycle.
- Both hosts pass selected manifest `path` mandates and policies explicitly to native delegates. Ponytail applies by default when exposed. Claude's plugin `SubagentStart` hook injects it. Other hosts paste it.
- Shared formatting instructions name changed paths. Only the native formatter hook uses the file-path environment variable.
- Each generated agent and skill gets a grounding sidecar. It holds a project summary, focus features and recorded risks. Bodies point at it, so a feature doc edit never changes a body (`dummyindex/context/domains/equip/generate/grounding.py:74-133`). `apply` and `refresh` write it (`dummyindex/context/cli/equip/verbs.py:140`).
- Implementer, tester, verifier and testing specialists keep the current deliverable during baseline investigation. Acceptance and affected checks run first. Baselines use a separate checkout or copy (`dummyindex/skills/equip/templates/tester-agent.md.tmpl:40-50`, `dummyindex/skills/equip/templates/verify-skill.md.tmpl:40-51`).
- `apply --source [--yes]` replaces eligible template specialists with upstream skills. Targets have dimension `None` or `procedure` (`dummyindex/context/cli/equip/source.py:235-250`). Channels run in order until one qualifies: seed marketplaces incl. ECC, skills.sh, GitHub (`dummyindex/context/cli/equip/source.py:313-317`).
- Only `skills/<name>/SKILL.md` counts. Fetch pins a commit sha. `block:` codes always reject. `warn:` codes or untrusted repos need `--yes`, run-wide (`dummyindex/context/domains/equip/plugins/sourcing.py:225-227`). The body is a repo overlay plus verbatim upstream text (`dummyindex/context/domains/equip/generate/sourced.py:52-68`).

## Ownership and lifecycle

`EquipmentItem` records source, capabilities, grounding, optional specialist invariants, version and `origin_hash`, plus plugin provenance (`dummyindex/context/domains/equip/models.py:77-118`). Optional `capability_id`, `package_version`, `package_source` and `package_sha256` identify the reusable template. `dimension` marks only dimensioned specialists. `project_binding` holds stack, commands, framework and convention paths. Schema stays v4 (`dummyindex/context/domains/equip/constants.py:13`).

Each item also records `requested_by`, `scope` and `task_refs`. A baseline item is project scope. A proposal-only item is task scope with a `proposal:<slug>` ref. A re-apply stops re-rendering a task-scoped specialist when its refs are finished (`dummyindex/context/cli/equip/dispatch.py:901-953`, `dummyindex/context/domains/equip/generate/fresh.py:33-76`). Apply carries forward that record, unrelated plugins, adopted entries and stale-named generated entries.

Specialist invariants are exact, slot-free literal substrings. Pristine renders must contain each one (`dummyindex/context/domains/equip/generate/specialists.py:174`, `tests/context/domains/equip/test_equip_specialist_invariants.py:60-70`). Manifest invariants are metadata only.

Recorded hashes own only their recorded paths. Edited, unreadable and symlinked files are preserved. A pointer is pristine when its skeleton matches, whatever its description (`dummyindex/context/domains/equip/generate/adapters.py:117-120`). Capability attribution hashes raw bytes (`dummyindex/context/domains/equip/identity.py:31-50`).

- `status` reports ownership states and missing plugin usage docs.
- `refresh` re-renders pristine bodies. User-owned, missing, evolved and sourced bodies are skipped (`dummyindex/context/domains/equip/lifecycle/status.py:250-256`). Broken specialist invariants remain visible.
- `patch --item NAME --from-file F` applies an exact-once old/new replacement, updates the baseline and bumps the patch version (`dummyindex/context/domains/equip/lifecycle/evolve.py:23-68`).
- `reset NAME` restores the baseline. For sourced items it also clears origin fields and restores template invariants (`dummyindex/context/domains/equip/lifecycle/status.py:315-360`). `remove NAME --delete-file` removes a file-backed entry. `uninstall` keeps user-owned bodies.
- Sourced items keep `source=generated` plus origin fields (`dummyindex/context/domains/equip/lifecycle/status.py:124-126`). Plain `apply` keeps them and prints `(sourced, kept)`. Upstream change only reports `needs-reverify` (`dummyindex/context/cli/equip/source.py:253-271`).

The specialist library (`dummyindex/context/domains/equip/lifecycle/library.py:111-135`) stores body and lesson under `.context/equipment/library/`. `_safe_id` rejects unsafe IDs (`dummyindex/context/domains/equip/lifecycle/library.py:79-85`). `reuse_capability` re-baselines `origin_hash` (`dummyindex/context/domains/equip/lifecycle/library.py:191-216`).

## Native integrations and verification

Discovery, approved installation, vendoring, `verify` and usage playbooks live in `dummyindex/context/cli/equip/install.py`, `dummyindex/context/cli/equip/discover.py` and `dummyindex/context/cli/equip/plugin_state.py`. `install` records the plugin in `config.toml` when present (`dummyindex/context/cli/equip/install.py:447-480`). `verify` honours `--root` (`dummyindex/context/cli/equip/plugin_state.py:88-106`). Installer defaults and session hooks: `.context/features/install-surface/spec.md`.

`capability_identity` returns the SHA256 of loaded bytes. A declared ID or trigger alone does not prove loading or usefulness. Deterministic tests establish ownership, path resolution, adapter behavior and reuse, not model obedience.
