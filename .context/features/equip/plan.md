# Shared project capabilities and native discovery — plan

`confidence: INFERRED`

## Bounded context

Equip prepares and maintains capability bodies plus the `.context/equipment.json` registry. Canonical bodies: `.context/equipment/<name>.md`. Optional Claude files are discovery pointers, not another implementation (`dummyindex/context/domains/equip/generate/catalog.py:53`, `dummyindex/context/domains/equip/generate/adapters.py:23-35`).

CLI owns preparation and lifecycle orchestration. Domain modules own stack analysis, catalog decisions, rendering, grounding, hash classification and patches. Host workflows execute selected mandates. Installer linking and plugin trust stay separate.

## Preparation pipeline and patterns

1. `run_apply` defaults to portable `agents` and resolves flags and root (`dummyindex/context/cli/equip/dispatch.py:179-226`). `_run_apply` reads prior equipment, stack and conventions. It asks `build_catalog` for the core four, earned specialists and formatter-hook intent (`dummyindex/context/cli/equip/dispatch.py:283-443`, `dummyindex/context/domains/equip/generate/catalog.py:162-209`). `detect_stack` adds data-store and search evidence (`dummyindex/context/domains/equip/generate/detect.py:145-183`).
2. `render_generated_set` emits `(EquipmentItem, path, content)` triples. It strips native tool-permission metadata and fills `{{focus_query}}` from the first capability (`dummyindex/context/domains/equip/generate/plan.py:25-130`). `_stamp_rendered` then sets scope, task refs and `requested_by` (`dummyindex/context/cli/equip/dispatch.py:901-953`).
3. `source_rendered` swaps eligible triples before dry-run or apply (`dummyindex/context/cli/equip/source.py:274-357`). Pure policy: `dummyindex/context/domains/equip/plugins/sourcing.py` and `dummyindex/context/domains/equip/generate/sourced.py`. Network runs only via `discover._RUNNER`, so `--dry-run --source` still fetches.
4. Dry-run previews the same decisions without writes (`dummyindex/context/cli/equip/dispatch.py:444-507`). Apply preserves user-owned and evolved bodies and keeps pristine sourced bodies (`dummyindex/context/cli/equip/dispatch.py:574-587`). Only pristine legacy migration replaces a recorded old native body (`dummyindex/context/domains/equip/generate/adapters.py:131-167`). Apply writes the manifest, then the grounding sidecars (`dummyindex/context/cli/equip/dispatch.py:739-745`).

## Lifecycle and ownership decisions

**Hash-based ownership**: equal baseline means pristine. Changed content stays user-owned. Specialist invariant strings separate harmless customization from invariant alarm. They authorize neither overwrite nor rebaselining (`dummyindex/context/domains/equip/lifecycle/status.py:129-153`). Pristine templates must already contain each invariant (`dummyindex/context/domains/equip/generate/plan.py:97`, `tests/context/domains/equip/test_equip_specialist_invariants.py:60-70`).

**Sourced items**: `is_sourced` marks upstream bodies, not templates (`dummyindex/context/domains/equip/lifecycle/status.py:124-126`). Refresh never rewrites them (`dummyindex/context/domains/equip/lifecycle/status.py:250-256`). Reset clears origin fields (`dummyindex/context/domains/equip/lifecycle/status.py:342-351`).

**Task scope**: a proposal-only specialist is task scoped. Re-apply renders it only while a ref is live, and GC retires the carried record. Liveness comes from one GC function (`dummyindex/context/domains/equip/generate/fresh.py:33-76`).

`apply_patch` is the exact-once learning seam. It replaces one occurrence, updates content, baseline and version, then persists the manifest (`dummyindex/context/domains/equip/lifecycle/evolve.py:23-68`). Refresh and reset reuse `fresh_rendered`, as apply does (`dummyindex/context/domains/equip/generate/fresh.py:136-179`, `dummyindex/context/domains/equip/lifecycle/status.py:201-360`). Evolved or user-owned bodies never silently become fresh templates.

The specialist library stores body and lesson separately. `reuse_capability` restores a body and re-baselines `origin_hash` (`dummyindex/context/domains/equip/lifecycle/library.py:191-216`). `reverify` returns `needs-reverify` on any changed body or grounding hash (`dummyindex/context/domains/equip/lifecycle/library.py:219-233`).

Each file write is atomic, not the operation. Apply restores converted legacy pointers only on later required-write failures. Canonical files, settings and registry have no shared rollback (`dummyindex/context/cli/equip/dispatch.py:536-543`, `dummyindex/context/cli/equip/dispatch.py:624-626`, `dummyindex/context/cli/equip/dispatch.py:739-742`).

## Dependencies and feedback

Upstream: context spine, conventions, project commands, prior manifest and proposal capability requests. Build dispatch uses each recorded `role_path`, including a preserved legacy path (`dummyindex/context/cli/build_loop/waves.py:302`). It never assigns domain-dimension agents as build targets (`dummyindex/context/cli/build_loop/waves.py:154-156`). `capability_identity` hashes loaded bytes. Qualification also accepts a matching baseline with normalized newlines (`dummyindex/context/domains/equip/identity.py:31-50`).

Build learning returns explicit patches. They are artifact feedback, not proof that a model obeyed the mandate. Adapters point at that body and are never a second learning target.

## Verification seam

Adapter and shared-preparation tests cover migration, collisions and preservation: `tests/context/domains/equip/test_equip_adapters.py` and `tests/context/cli/equip/test_shared_preparation.py`. `tests/context/domains/equip/test_equip_grounding.py` pins sidecar bytes. `tests/context/cli/equip/test_equip_install_writeback.py` pins the `config.toml` write-back. Library tests: `tests/context/domains/equip/test_equip_library.py` and `tests/context/cli/equip/test_equip_reuse.py`. Sourcing tests: `tests/context/cli/equip/test_equip_source_apply.py` and `tests/context/domains/equip/test_equip_sourcing.py`.
