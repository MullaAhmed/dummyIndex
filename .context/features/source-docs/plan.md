# Source-doc catalog — plan

confidence: INFERRED

## Bounded context

This feature owns one thing: grading prose docs against the current AST and persisting the verdict. It does *not* own doc-text extraction (`pipeline/io/detect.py`) or the `PROJECT.md` rendering (`output/docs.py`). The boundary is the `DocCatalog` dataclass. Everything inside `domains/source_docs/` produces it. Everything outside consumes it.

**Package** `dummyindex/context/domains/source_docs/` (one module per phase, per the folder-organization convention):

- `discovery.py` — *catalog discovery*: well-known files/dirs + root `*.md`/`*.rst` (`discover_default_doc_paths:58-96`).
- `refs.py` — *readers + refs*: doc-text/title/heading extraction, ref extraction, broken-ref cross-check.
- `keys.py` — *refs* (whitelist feed): `harvest_json_keys:15-46` harvests repo JSON schema keys.
- `catalog.py` — the *confidence-grading* orchestrator: `build_doc_catalog:98-196`.
- `models.py` — `DocEntry` / `DocCatalog` frozen dataclasses.
- `writers.py` / `readers.py` — *writers*: `INDEX.{json,md}` atomic I/O.
- `constants.py` — thresholds + advisory banner; `__init__.py` — public surface.

**Cross-area touch-points** (kept out of the package on purpose):
- `dummyindex/context/enums.py:13-35` — `DocConfidence` and `DOC_CONFIDENCE_ORDER` (shared, not source-docs-local).
- `dummyindex/context/pipeline/io/detect.py` — PDF/office → markdown conversion (upstream of the reader).
- `dummyindex/context/output/docs.py` — `PROJECT.md` description + "Existing documentation" renderer (downstream consumer).

Tests: `tests/context/domains/test_source_docs.py`, `tests/context/output/test_docs.py`.

## Pattern catalog (named at path:range)

| Pattern | Symbol | Location |
|---|---|---|
| **Catalog discovery** | `discover_default_doc_paths` | `discovery.py:58-96` |
| **Reader** (text) | `extract_doc_text` / `extract_title_and_headings` | `refs.py` |
| **Reader** (refs) | `extract_code_refs` (strips fences, keeps backticked code-shaped tokens) | `refs.py:269-283` |
| **Ref shape gate** | `looks_like_code_ref` (conservative — prefers a miss to a false flag) | `refs.py:163-196` |
| **Ref cross-check** | `find_broken_refs` (a ref matches if any rule matches) | `refs.py:286-345` |
| **Whitelist feed** | `harvest_json_keys` (cap 5000) | `keys.py:15-46` |
| **Confidence grading** | `_classify_confidence` | `catalog.py:65-88` |
| **Age bucketing** | `_classify_age` | `catalog.py:56-62` |
| **Orchestrator** | `build_doc_catalog` | `catalog.py:98-196` |
| **Writer** (md table) | `_render_catalog_md` | `writers.py:36-108` |
| **Writer** (JSON) | `write_text_unless_stamp_only` over `write_text_atomic` | `writers.py:31`, `shared/atomic_io.py:132-146` |
| **Writer** (md) | `write_text_atomic` (unique temp + `replace`) | `writers.py:32`, `shared/atomic_io.py:120` |

## Flow (one orchestrator, three stages)

`build_doc_catalog` (`catalog.py:98-196`) runs each discovered doc through three stages.

1. **Read** — `read_bytes()` gives `sha256` and `stat`. Then `extract_doc_text` reads markdown directly. PDF, docx, and xlsx go through `detect.py`. Then `extract_title_and_headings` and `extract_code_refs` run (`catalog.py:132-139`).
2. **Cross-check** — `find_broken_refs` matches each backticked token against AST symbols, repo file paths, JSON keys, then the framework whitelist. `broken_ratio = len(broken)/len(refs)`, or `0.0` when there are no refs (`catalog.py:140-146`).
3. **Grade** — fold `broken_ratio`, the age bucket (`newest_code_mtime − doc_mtime`), and a broken-count floor into `high/medium/low`. Emit a frozen `DocEntry` (`catalog.py:148-181`).

Entries sort by confidence, then path (`catalog.py:185`). `write_catalog` serializes the `DocCatalog` to `.context/source-docs/INDEX.{json,md}` atomically. Identical inputs give byte-identical output. A run that differs only in `generated_at` leaves `INDEX.json` untouched.

## Data model

**`DocEntry`** (frozen, `models.py:15-76`): `path`, `abs_path`, `doc_type`, `title`, `headings`, `sha256`, `size_bytes`, `mtime`, `age_delta_seconds`, `age_bucket`, `referenced_count`, `broken_refs`, `broken_ratio`, `confidence`, `is_external`, `source_root`. `to_dict` rounds `broken_ratio` to 4 places (`models.py:47`). `from_dict` tolerates missing keys with defaults.

**`DocCatalog`** (frozen, `models.py:80-109`): `schema_version` (=1, `constants.py:5`), `generated_at` (ISO seconds), `repo_root`, `docs`, `extra_doc_roots`, `default_discovery_used`. `to_dict` adds derived `doc_count` and `by_confidence` (`_confidence_breakdown`, `models.py:112-116`).

**Tunable thresholds** (`constants.py:8-10`): `_HIGH_BROKEN_RATIO=0.10`, `_LOW_BROKEN_RATIO=0.40`, `_MIN_BROKEN_FOR_LOW=4`.

**Age buckets** (`_classify_age`, `catalog.py:56-62`): `fresh`, `recent`, `aging`, `stale`, `old`, or `unknown` with no code mtime. The spec lists the thresholds.

**Whitelists** (`refs.py:26-160`): `_PROSE_WHITELIST` (English filler in backticks) and `_FRAMEWORK_WHITELIST` (Claude Code tools/hooks, `.context/` artifact filenames, dummyindex schema field names). `extra_names` (typically `harvest_json_keys` output) extends both per repo.

## Dependencies surfaced

**Feeds (this feature is the producer):**
- **`PROJECT.md`** ← `output/docs.py:generate_project_md:128` prefers the highest-confidence non-`low` README's first paragraph for the description. It appends an "Existing documentation" section (`_render_doc_section:258`). A grading change here moves the blurb.
- **`features/<id>/docs.md`** — `domains/features/docs.py` links catalog docs to each feature and shows their confidence and broken refs. It caps the list at top N (test `test_feature_docs_caps_at_top_n`).
- **The council** consumes this catalog as trusted evidence. This engine emits its doc-confidence.

**Depends on (this feature is the consumer):**
- `pipeline/io/detect.py` — office→markdown sidecars + on-demand PDF text. A converter change shifts extracted ref tokens.
- `context/enums.py:DocConfidence` — shared enum. The `__str__` pin (below) lives there, not here.
- `.context/map/symbols.json` / detected `file_paths` — the AST symbol set and full path-set that `find_broken_refs` matches against.

## Key decisions (promoted)

- **Deterministic, AST-grounded grading — never modelled.** Confidence is *computed*, so the catalog is reproducible and trusted as evidence. Stable sort, sorted JSON, and an ISO-seconds timestamp give byte-identical re-runs (sort at `catalog.py:185`, timestamp at `:189-191`). This is the load-bearing decision. Everything else serves it.
- **Conservative ref extraction.** `looks_like_code_ref` would rather miss a real ref than flag English prose as broken (`refs.py:163-196`). Fenced blocks are stripped entirely before tokenizing (`refs.py:271-272`). False *broken* flags erode trust faster than missed refs.
- **Tiny-doc floor (`_MIN_BROKEN_FOR_LOW=4`).** It stops a one-line ADR that names a feature by example from dropping to `low` (`_classify_confidence:65-88`).
- **`unknown` age maps to `high` at low broken-ratio.** A first build with no comparable code mtime must not mass-demote every doc (`catalog.py:86-87,148-150`).
- **Widened path-set.** `file_paths` is the *full* detected set, not code-only: code, docs, papers, and config. Prose cites READMEs, schema JSON, and generated artifacts. A code-only set drives false `broken_refs` (`build_doc_catalog:110-117`).
- **`DocConfidence.__str__ = str.__str__`.** Pins the enum to its value across the Python 3.11 `Enum.__format__` change. `INDEX.md` never leaks `DocConfidence.LOW` (`context/enums.py:25-28`). Verified by `test_doc_confidence_str_is_value_not_enum_repr`.
- **Atomic, byte-faithful writes.** Both files use the shared helpers: a unique temp file plus `replace`, per the data-access convention (`writers.py:31-32`). A concurrent reader never sees a half-written `INDEX`.
- **External docs** keep absolute `path`, `is_external=True`, and `abs_path` as an audit trail. In-repo docs stay repo-relative POSIX, per the no-absolute-leakage convention (`catalog.py:91-95`, `158-181`).

## Open questions

- `find_broken_refs` rebuilds `file_basenames` per call (`refs.py:301`). On a large corpus, the path-set is re-derived per doc. Acceptable at current scale.
- Each doc's bytes are read twice: `read_bytes()` for `sha256`, then `extract_doc_text()` (`catalog.py:132-137`). Fine for prose, not for very large PDFs.
- `harvest_json_keys` caps at 5000 keys (`keys.py:15`). On huge JSON corpora, legitimate schema names past the cap can be reported broken. No signal surfaces when the cap is hit.
- Age uses one `newest_code_mtime` scalar, not the subsystem a doc covers. Coarse but cheap.
