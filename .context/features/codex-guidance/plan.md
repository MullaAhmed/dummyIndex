# Codex Guidance Architecture Plan

confidence: INFERRED

## Bounded context

Codex Guidance owns the policy and lifecycle for dummyindex-managed Codex instruction files. It decides which Codex configuration layers are observable and which project-relative candidates are safe. It also decides the active target and whether the complete managed block fits Codex's byte budget. It also decides how project-block ownership survives refresh and how managed blocks are removed. It does not own Codex configuration authoring, generic managed-block mutation, project installation orchestration, indexing, reconcile policy, or source-document discovery. Those systems consume this feature's policy or provide its lower-level write primitive (`dummyindex/context/codex_guidance.py:1-7`, `dummyindex/context/output/agents_md.py:1-23`).

## Where it lives

- `dummyindex/context/codex_guidance.py` is the policy kernel. It is stdlib-only and centralizes Codex-home resolution, configuration overlays, trust checks, fallback normalization, byte budgets, and path classification (`dummyindex/context/codex_guidance.py:9-18`, `dummyindex/context/codex_guidance.py:21-243`).
- `dummyindex/context/output/agents_md.py` is the lifecycle adapter. It renders host-neutral managed bodies and ownership metadata. It resolves project/global targets, validates scope and budget, and delegates managed-block mutation. It discovers stale managed fallbacks and aggregates cleanup results (`dummyindex/context/output/agents_md.py:27-33`, `dummyindex/context/output/agents_md.py:79-233`, `dummyindex/context/output/agents_md.py:236-492`).
  The bodies contain no Codex-only identity or invocation syntax.
  `_PROJECT_BLOCK` lists `dummyindex`, `dummyindex-plan`, `dummyindex-build`, and the family.
  It says to invoke skills "through whatever mechanism your host uses to invoke an installed skill".
  It also says to use "your host's own session/usage reporting".
  `_GLOBAL_BLOCK` says the skill family is invoked "however your host exposes an installed skill".
  The former `$dummyindex`, "Codex skill family", and Codex `/status`/`/usage` sentinels are gone.
  `test_project_and_global_bodies_are_host_neutral` asserts they stay absent (`dummyindex/context/output/agents_md.py:36-72`, `tests/context/output/test_agents_md.py:98-128`).
  Only the `AGENTS_BEGIN_MARKER`/`AGENTS_END_MARKER` byte strings still carry the `codex` token.
  They include the literal `dummyindex install --platform codex`, pinned verbatim so 0.33.0-era installs keep matching (`dummyindex/context/output/agents_md.py:27-30`, `tests/context/output/test_agents_md.py:88-95`).
- `dummyindex/context/output/bootstrap.py` is upstream infrastructure, not part of this bounded context. Codex Guidance reuses its marker parser and atomic, byte-preserving insertion/removal primitives with place-first semantics (`dummyindex/context/output/bootstrap.py:90-210`, `dummyindex/context/output/agents_md.py:17-23`, `dummyindex/context/output/agents_md.py:117-136`).
- `tests/context/output/test_agents_md.py` is the behavioral contract for precedence, trust, scope containment, byte budgets, ownership, byte preservation, idempotency, and best-effort cleanup (`tests/context/output/test_agents_md.py:70-967`).

## Architecture in three sentences

The policy kernel overlays observable system, user, and explicitly trusted project configuration, then emits normalized candidates and limits (`dummyindex/context/codex_guidance.py:37-173`). Lifecycle adapter's plan/apply split: `_project_guidance_plan` decides target, ownership, scope, and budget; preflight returns only the path without writing (`dummyindex/context/output/agents_md.py:117-195`). Cleanup scans beyond current configuration, then removes each owned block independently and returns successes and failures (`dummyindex/context/output/agents_md.py:289-380`, `dummyindex/context/output/agents_md.py:417-492`).

## Patterns named

- **Policy kernel:** one stdlib-only module defines instruction discovery semantics. Consumers include file detection, doc collection, reconciliation, source-doc discovery, onboarding, and guidance output (`dummyindex/context/codex_guidance.py:1-18`, `dummyindex/context/pipeline/io/detect.py:10-13`, `dummyindex/context/build/common.py:15-20`, `dummyindex/context/build/reconcile.py:39-42`, `dummyindex/context/domains/source_docs/discovery.py:7-10`).
- **Trust-gated configuration overlay:** system config is lowest precedence, and user config overlays it. Repository config participates only when the resolved root has an exact trusted entry in user-owned config (`dummyindex/context/codex_guidance.py:141-173`, `dummyindex/context/codex_guidance.py:198-220`).
- **Plan/apply split:** `_project_guidance_plan` is the single deterministic decision seam for preflight and writes. It prevents bootstrap from re-deciding target or ownership (`dummyindex/context/output/agents_md.py:117-195`).
- **Marker-bounded ownership:** dummyindex owns only content between exact managed markers. Project metadata distinguishes explicit install, user auto-init, and legacy unowned blocks (`dummyindex/context/output/agents_md.py:27-33`, `dummyindex/context/output/agents_md.py:364-414`).
- **Fail-closed filesystem boundary.** Normalized relative fallbacks and resolved containment checks prevent configured paths or symlinks from escaping project or Codex-home scope. Code: `dummyindex/context/codex_guidance.py:223-243`, `dummyindex/context/output/agents_md.py:277-304`, `dummyindex/context/output/agents_md.py:389-455`. Byte-budget validation runs before mutation. On refresh, `in_place` makes it count the user bytes before the block (`dummyindex/context/output/agents_md.py:417-455`, `tests/context/output/test_agents_md.py:751-779`).
- **Bounded stale-resource discovery:** uninstall scans for old managed fallbacks with explicit depth, file-count, byte, directory, and symlink limits (`dummyindex/context/output/agents_md.py:60-98`, `dummyindex/context/output/agents_md.py:289-380`).
- **Best-effort batch cleanup:** malformed or unsafe files become `AgentsMdCleanupIssue` records while safe targets continue through removal (`dummyindex/context/output/agents_md.py:79-114`, `dummyindex/context/output/agents_md.py:417-492`).

## Dependencies surfaced

### Upstream

- Python path, environment, and TOML facilities supply all policy-kernel dependencies. Python 3.10 uses the `tomli` compatibility import (`dummyindex/context/codex_guidance.py:9-18`).
- Shared bootstrap infrastructure supplies `ALWAYS_ON_OUTPUT_POLICY`, marker-span validation, idempotent place-first insertion, byte-preserving removal, and atomic file writes (`dummyindex/context/output/agents_md.py:17-23`, `dummyindex/context/output/bootstrap.py:33-59`, `dummyindex/context/output/bootstrap.py:90-210`).

### Downstream

- Installer and init/bootstrap commands create global or project guidance (`dummyindex/context/installer/install/orchestrate.py:409-411`, `dummyindex/context/installer/install/project_init.py:103`, `dummyindex/context/installer/install/project_init.py:142`).
- The dual-host bootstrap preflights both Claude and Codex targets before either write (`dummyindex/context/cli/init.py:201-212`, `dummyindex/context/cli/bootstrap.py:36-72`).
- Repair-on-reinstall imports the policy kernel's Codex-home resolver (`dummyindex/context/installer/repair.py:16`).
- `plan_repairs` stamps the active Codex home onto the frozen `RepairPlan` (`dummyindex/context/installer/repair.py:94`, `dummyindex/context/installer/repair.py:374`).
- `describe_plan` prints it as the first line of the repair report (`dummyindex/context/installer/repair.py:511`).
- `context upgrade` refreshes an existing project block through `refresh_project_agents_md` (`dummyindex/context/build/context_upgrade.py:580-589`).
- Uninstall consumes ownership-filtered cleanup results. It reports per-file failures without failing unrelated removal (`dummyindex/context/installer/uninstall.py:185-234`).
- Onboarding uses active instruction candidates to infer Codex host coverage from exact managed markers (`dummyindex/context/cli/onboard.py:209-246`).
- File detection, document collection, reconcile filtering, and source-doc discovery use the same instruction-path policy. Managed guidance is not treated as project content (`dummyindex/context/pipeline/io/detect.py:489`, `dummyindex/context/build/common.py:59-68`, `dummyindex/context/build/reconcile.py:203`, `dummyindex/context/domains/source_docs/discovery.py:66-71`).

### Cycle check

Dependency direction is acyclic in the inspected source. `codex_guidance.py` imports only stdlib/TOML compatibility modules, without CLI, installer, pipeline, build, or output imports. `agents_md.py` imports the policy kernel and sibling bootstrap infrastructure. CLI, installer, pipeline, build, and source-doc modules import downward into those APIs. No reverse import comes from the kernel or adapter (`dummyindex/context/codex_guidance.py:9-18`, `dummyindex/context/output/agents_md.py:10-23`).

## Data model

- `CODEX_INSTRUCTION_PRECEDENCE` is the ordered standard candidate pair `AGENTS.override.md`, `AGENTS.md`; validated project fallbacks append after it without duplicates (`dummyindex/context/codex_guidance.py:21-25`, `dummyindex/context/codex_guidance.py:37-67`, `dummyindex/context/codex_guidance.py:90-101`).
- Effective Codex configuration remains transient ordered dictionaries. Invalid or unreadable layers are absent, and a valid empty higher-precedence fallback list deliberately clears a lower layer (`dummyindex/context/codex_guidance.py:37-67`, `dummyindex/context/codex_guidance.py:141-195`).
- Project ownership is a closed string set: `project` and `user-auto-init`. A managed block with no single valid owner is legacy-unowned (`dummyindex/context/output/agents_md.py:31-33`, `dummyindex/context/output/agents_md.py:383-414`).
- `AgentsMdCleanupIssue(path, message)` and `AgentsMdCleanupResult(removed, errors)` are frozen result records for independent cleanup outcomes (`dummyindex/context/output/agents_md.py:79-114`).

## Key decisions

- Keep project and global selection semantics distinct. Project selection follows Codex discovery: first existing regular candidate, including an empty override. Global registration uses the first nonwhitespace standard candidate and otherwise creates `AGENTS.md` (`dummyindex/context/output/agents_md.py:198-214`, `dummyindex/context/output/agents_md.py:236-286`).
- Place the Codex managed block first. This keeps dummyindex guidance inside Codex's configured instruction-byte window. The shared writer preserves BOM and all user bytes outside the block (`dummyindex/context/output/bootstrap.py:157-210`, `dummyindex/context/output/agents_md.py:117-136`, `dummyindex/context/output/agents_md.py:389-455`).
- Require explicit user trust before repository configuration can redirect guidance or change its budget. Trust keys do not resolve configured aliases, preventing stale trusted symlinks from transferring trust (`dummyindex/context/codex_guidance.py:141-173`, `dummyindex/context/codex_guidance.py:198-220`).
- Preserve ownership on refresh. User auto-init may refresh an explicit or legacy block but does not claim it. Owner-filtered uninstall removes only an exact owner match (`dummyindex/context/output/agents_md.py:166-195`, `dummyindex/context/output/agents_md.py:383-414`, `dummyindex/context/output/agents_md.py:471-488`).
- Treat malformed current state conservatively. Unreadable active candidates stay selected, so bootstrap surfaces the real error. Out-of-scope targets are rejected. Malformed cleanup targets stay unchanged while other targets proceed (`dummyindex/context/output/agents_md.py:257-304`, `dummyindex/context/output/agents_md.py:417-492`).

## Open questions

- Runtime `-c` overrides, selected profiles, and launch-directory nested project layers remain outside the standalone CLI's observation boundary (`dummyindex/context/codex_guidance.py:141-150`). Any future parity work must obtain those values from Codex rather than infer them from persistent files.
- Outside-project absolute paths collapse to a basename for conservative instruction classification. This protects explicitly supplied external standard guidance but can classify more files than a live Codex launch-directory search (`dummyindex/context/codex_guidance.py:111-138`, `dummyindex/context/codex_guidance.py:236-243`).
- Global selection is content-based while project selection is existence-based. The difference is source-evidenced and tested. Callers must not factor the selectors into one helper without preserving both contracts (`dummyindex/context/output/agents_md.py:236-286`).
