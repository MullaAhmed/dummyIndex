# Tree abstract enrichment — plan

`confidence: INFERRED`

## Bounded context

`dummyindex/context/domains/enrich.py` owns the enrichment worklist and tree writeback. `dummyindex/context/cli/enrich.py` validates CLI arguments and payloads and maps outcomes to exit codes. Both layers perform filesystem I/O. The authoring step belongs to the host workflow, not a Python model client. Co-clustered CLI and query tests do not make other CLI or retrieval domains part of enrichment.

The frozen records are `EnrichNode`, `EnrichBatch`, `EnrichPlan` and `ApplyResult` (`dummyindex/context/domains/enrich.py:24-83`, `dummyindex/context/domains/enrich.py:184-195`). The shared dispatcher exposes `enrich-plan` and `enrich-apply`. This feature consumes that dispatch seam (`dummyindex/context/cli/__init__.py:99-100`).

## Plan, author, apply

1. `build_plan` resolves the context directory and walks `tree.json` in pre-order. It selects nodes with `EXTRACTED` confidence **or** a `source-stale` label. Project and directory nodes form `structure`. File nodes and their selected symbols form `file_subtree` batches. A file node need not be selected for its stale child to enter a batch (`dummyindex/context/domains/enrich.py:86-173`).
2. `run_plan` migrates the context layout, then atomically writes `.context/cache/_enrich_plan.json`. The host authors a string-to-string update mapping outside the process. The workflow is plan and apply, not one transaction (`dummyindex/context/cli/enrich.py:12-51`, `dummyindex/context/build/upgrade.py:521-531`, `dummyindex/context/domains/enrich.py:176-181`).
3. `run_apply` validates the mapping shape. `apply_updates` checks IDs against the current tree, applies known entries and replaces `tree.json`. `_apply` sets the abstract and `INFERRED`, and clears `source-stale` on changed entries. An identical abstract and confidence is a no-op for that node (`dummyindex/context/cli/enrich.py:54-123`, `dummyindex/context/domains/enrich.py:198-218`, `dummyindex/context/domains/enrich.py:259-276`).

## Dependencies and feedback

The deterministic backbone supplies the tree and stale labels. The host consumes the plan and supplies authored updates. The written tree feeds future tree navigation and the next plan. This is data feedback through the tree, not a Python dependency on the authoring model. Enrichment runs after Phase 4 and before Phase 5 reconcile (`dummyindex/skills/council/52-tree-enrich.md:3`). The domain never accepts a run-mode flag.

## Decisions and limits

- Per-file batches permit incremental authoring. `structure` holds project and directories. File heads stay in their file batches (`dummyindex/context/domains/enrich.py:126-154`). A host that wants a skeleton-only pass must filter node kinds.
- Apply accepts any current tree ID, not only IDs from the latest worklist. Unknown IDs are reported after known updates are written. The CLI exits `1` for that partial result (`dummyindex/context/domains/enrich.py:209-218`, `dummyindex/context/cli/enrich.py:115-122`).
- Temp-file replacement prevents a partial-file publish. It adds no project lock and detects no intervening tree generation (`dummyindex/context/domains/enrich.py:176-181`, `dummyindex/context/domains/enrich.py:215-217`).
- Workflow prose disagrees on light mode. The phase says on in every mode, and the mode table says skip. The mode-agnostic domain cannot settle it (`dummyindex/skills/skill.md:357`, `dummyindex/skills/council/52-tree-enrich.md:5`, `dummyindex/skills/council/52-tree-enrich.md:28`).

## Verification seam

`tests/context/domains/test_enrich.py:35-159` covers planning, file grouping, writeback, unknown IDs and repeated applies. Its CLI checks cover scratch-plan placement, layout migration, payload validation and exit behavior (`tests/context/domains/test_enrich.py:166-296`).
