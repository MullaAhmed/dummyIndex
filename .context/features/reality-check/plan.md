# reality-check — plan

`confidence: INFERRED`

## Bounded context

One domain, one job: fact-check curated prose against the extraction backbone and the real tree. It can also reset the feature confidence. It owns no source truth. It reads three artefacts (symbols, call graph, file paths) and the feature docs. It writes to three places: its two report files and the feature `confidence` in `feature.json`. The confidence change mirrors into `INDEX.json`.

The package has five modules and a façade. They layer as models, extract, verify, render, confidence.

| Module | Concern | Depends on |
| --- | --- | --- |
| `models.py` (56 lines) | data only | none |
| `extract.py` (90) | doc text to claims | `models` |
| `verify.py` (508) | claims and backbone to verdicts | `models`, `extract`, `dev_pick` |
| `render.py` (64) | report to files | `models` |
| `confidence.py` (198) | demote and promote | `models`, `pipeline.enums` |
| `__init__.py` (87) | public façade | all of the above |

`cli/reality_check.py` (101 lines) is the only caller. It imports the package lazily inside `run`, which keeps the import cost off the CLI cold path (`cli/reality_check.py:19-25`). The dispatch table maps it at `cli/__init__.py:48,142`.

## Architecture: extract, verify, mirror

`reality_check_feature` (`verify.py:56-114`) loads four artefacts once (`verify.py:71-75`). The loaders are `_load_symbols`, `_load_call_edges`, `_load_file_paths`, and `_load_feature_files` (`verify.py:362-452`). Then three stages run:

1. **Extract.** Four regexes turn backticked prose into typed claims (`extract.py:30-43`). The extractor drops duplicates on `(kind, subject.lower, object.lower)` (`extract.py:59`). `plan.md`, `concerns.md`, and the legacy docs give all kinds (`verify.py:78-86`). `spec.md` gives `file:line` claims only (`verify.py:87-95`).
2. **Verify.** `_verify_claim` dispatches on `claim.kind` (`verify.py:117-219`). It returns a new claim through `_with_status` (`verify.py:321-330`). `_summarize` builds the frozen report (`verify.py:344-356`).
3. **Mirror.** `confidence.py` reads `report.has_contradictions` and `report.feature_id` only. It is the one write-back into the index.

`render.py` is a side sink off stage 2. It writes the two report files (`render.py:13-23`).

## Data model

`Claim` and `RealityReport` are frozen dataclasses with `to_dict()` (`models.py:11-56`). `Claim.object` is a string. For a `file:line` claim it holds the line, or `N-M` for a range (`models.py:17`, `extract.py:81-88`). `has_contradictions` is the single decision input for the exit code and for demote and promote (`models.py:43-45`).

Every loader degrades and never raises. A missing or corrupt JSON file gives an empty set (`verify.py:365-370`). A broken backbone then gives a degraded report, not a crash.

## Dependencies

The domain reads `map/symbols.json`, `features/symbol-graph.json`, `map/files.json`, `feature.json`, `meta.json`, and the feature `*.md` docs. Imports that cross a boundary:

- `verify.py:15` imports `dev_pick.read_feature_files`. It is the one cross-domain edge.
- `verify.py:16` imports `read_graph_payload` from `context.export.storage`.
- `verify.py:17-21` imports three path guards from `context.pipeline.io`.
- `verify.py:492` imports `resolve_recorded_root` from `context.build.meta`, lazily.
- `confidence.py:16` imports `ConfidenceLevel` from `context.pipeline.enums`.
- `render.py:8` imports `write_text_atomic` from `context.shared.atomic_io`.

The council skill `skills/council/45-reality-check.md` runs the CLI after each feature finishes Phase 3. No import cycle exists. `models` is a leaf, and nothing imports `__init__` inside the package.

## Decisions

- **Absence is not falsehood for outside referents.** The backbone indexes repo symbols only. `_is_external_reference` and the basename branch downgrade unknowns to `ambiguous` (`verify.py:280-302,253-261`).
- **Deterministic path precedence.** The same doc must give the same verdict. The resolver sorts candidates (`verify.py:246-248`). It breaks a tie with the feature `files` list (`verify.py:253-255`).
- **Edges match by normalized label, not id.** `_load_call_edges` strips the same decorations as `_bare_name`, so claims and edges compare alike (`verify.py:406-411`, `verify.py:333-341`).
- **Spec gets citations only.** Intent prose has no checkable shape, but its citations drift like any other (`extract.py:13-16`). Ranges are extracted because most citations in feature docs are ranges (`extract.py:38-39`).
- **Demote and promote are strict inverses.** Both are idempotent, and neither destroys data. Demote skips an `AMBIGUOUS` feature (`confidence.py:69-70`). Promote needs a valid stash (`confidence.py:115-119`).
- **Confine before open.** Docs and `meta.json` are untrusted, so every path goes through `resolve_under_root` first (`verify.py:264-277`).

## Open questions

- The legacy essay docs are still scanned (`extract.py:19-27`). Drop them once every feature has a re-run council. This is unsettled.
- `_load_call_edges` reads `links` and falls back to `edges` (`verify.py:413`). The dual key signals an unsettled graph schema upstream.
- `supporting.md` and `flows/*.md` are not read, so their citations go unchecked. Add them to `_LINE_ONLY_DOCS` if they should be.
