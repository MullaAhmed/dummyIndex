# Tree abstract enrichment — concerns

`confidence: INFERRED`

## Data integrity

- `dummyindex/context/domains/enrich.py:207-217` — Apply reads and replaces the whole tree. No generation check or project lock exists. Concurrent applies or rebuilds can overwrite each other. A stale mapping is checked only for current ID membership. Serialize these writes. Replan after backbone changes.
- `dummyindex/context/domains/enrich.py:264-273` — An `INFERRED` node with an identical abstract stays out of the update block. Its `source-stale` label remains, and planning selects it again (`dummyindex/context/domains/enrich.py:109-113`). An empty `updated` list does not prove stale labels were cleared.

## Security

- `dummyindex/context/cli/enrich.py:105-112`, `dummyindex/context/domains/enrich.py:262-273` — An authored update can persist instruction-like or very large prose as an `INFERRED` abstract. The boundary validates string types only. Host readers must treat abstracts as repository data, not instructions. The confidence label is provenance, not security approval.
- `dummyindex/context/cli/enrich.py:101`, `dummyindex/context/domains/enrich.py:101`, `dummyindex/context/domains/enrich.py:207` — The update JSON and the tree are parsed without a byte cap or full schema validation. An invalid update file now exits `2`. An oversized update file or a corrupt tree file can still crash or exhaust this local command. IDs never become filesystem paths.

## Product surface

- **Batch with one obsolete or mistyped ID.** Known IDs are written first. Then unknown IDs are listed and the CLI exits `1`. A nonzero exit can mean partial success, not rollback. The message cannot tell a typo from an ID renamed by a rebuild (`dummyindex/context/domains/enrich.py:209-218`, `dummyindex/context/cli/enrich.py:119-126`).
- **Many small file batches on a large tree.** Each apply rereads and rewrites all of `tree.json`, even when no abstract changes. Per-file authoring does not make storage incremental (`dummyindex/context/domains/enrich.py:198-218`).
- **Invalid or truncated update JSON.** The parse is guarded. An `OSError`, a decode error, or a `JSONDecodeError` prints `not valid JSON` and exits `2` (`dummyindex/context/cli/enrich.py:100-104`). A test covers it (`tests/context/domains/test_enrich.py:299-311`). No concern.
- **Planning has side effects.** `enrich-plan` also migrates managed ignore files, the legacy plan and retired paths (`dummyindex/context/cli/enrich.py:37`, `dummyindex/context/build/upgrade.py:521-531`).
- **Light-mode contradiction.** The phase says it runs in every mode, and the scope text says light skips. The host behavior depends on which text it follows (`dummyindex/skills/skill.md:357`, `dummyindex/skills/council/52-tree-enrich.md:28`).
