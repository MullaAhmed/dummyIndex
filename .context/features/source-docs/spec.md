# Source-doc catalog — spec

confidence: INFERRED

## Intent

Catalog the prose docs checked into a repo. Sources: README, CHANGELOG, `docs/`, ADR/RFC, `ARCHITECTURE.md`, `SECURITY.md`, `BRIEF.md`, any root `*.md`, plus `--docs` roots.

Grade each against the current AST so agents know which to trust.

Docs drift faster than code. This engine produces the `.context/source-docs/INDEX.{json,md}` catalog. Its `confidence`, `broken_refs`, and `age_bucket` signals warn readers before they quote a stale doc. This engine also emits the doc evidence the council consumes.

The grading is **deterministic** (no LLM). A doc's backticked code references are cross-checked against the symbol set, file paths, and harvested JSON keys. A doc that cites vanished symbols is demoted (`dummyindex/context/domains/source_docs/__init__.py:1-8`).

## User-visible behavior

The catalog is two artifacts under `.context/source-docs/`. Both are written atomically (`writers.py:21-33`). A rebuild that changes only `generated_at` skips the `INDEX.json` write. A no-op refresh then leaves tracked files clean (`write_text_unless_stamp_only`, `shared/atomic_io.py:132-146`, `writers.py:18,31`).

- **`INDEX.json`** — `DocCatalog.to_dict()` (`models.py:88-98`): `schema_version`, `generated_at`, `repo_root`, `default_discovery_used`, `extra_doc_roots`, `doc_count`, `by_confidence` (`{high, medium, low}` tally), and `docs[]`, one `DocEntry` each.
- **`INDEX.md`** — human table from `_render_catalog_md` (`writers.py:36-108`). It has an advisory banner, a `high · medium · low` count line, and a `| Doc | Type | Confidence | Broken refs | Age |` table. A "Low-confidence docs" section lists each low doc's broken refs, capped at 10 (`writers.py:89-100`). It also gives days predating the newest code, for `stale` and `old` docs (`writers.py:102-106`).

Per-doc signals (`DocEntry`, `models.py:15-76`):

- **`confidence`** — `"high" | "medium" | "low"` (`DocConfidence`, `context/enums.py:13-28`). `_classify_confidence` (`catalog.py:65-88`) derives it from broken-ref ratio, age bucket, and broken-ref count.
  - `low` when `broken_ratio ≥ 0.40` **and** `broken_count ≥ 4` (`constants.py:8-10`). Also `low` when `age_bucket ∈ {stale, old}` with any broken ref and `broken_count ≥ 4`.
  - `high` when `broken_ratio ≤ 0.10` and `age_bucket ∈ {fresh, recent}`. Also `high` when `≤ 0.10` with `age_bucket == unknown` (no code mtime to compare).
  - `medium` otherwise. The `broken_count ≥ 4` floor protects tiny docs. A one-ref doc with one broken ref stays `medium`, not `low` (`catalog.py:76-83`).
- **`broken_refs`** — tuple of backticked tokens that match no current symbol, file path, basename, framework name, or harvested key (`refs.py:286-345`). `broken_ratio = len(broken) / len(refs)`, or `0.0` when there are no refs (`catalog.py:146`).
- **`age_bucket`** — `fresh | recent | aging | stale | old | unknown`. Computed from `age_delta = newest_code_mtime − doc_mtime` against thresholds at -1s / 30d / 90d / 180d / ∞ (`catalog.py:27-33`, `_classify_age` `:56-62`). It is `unknown` without a code mtime (`catalog.py:148-153`).
- Also `path` (repo-relative POSIX, or absolute when `is_external`), `abs_path`, `doc_type`, `title`, `headings`, `sha256`, `size_bytes`, `mtime`, `referenced_count`, `is_external`, `source_root`.

Entries sort by confidence (high→low), then path. Re-runs on identical input are byte-identical (`catalog.py:183-185`).

Discovery: with no `--docs`, `discover_default_doc_paths` returns existing well-known files and dirs. It also returns every root-level `*.md`/`*.rst`, deduplicated and sorted, and skips Codex project instruction files (`discovery.py:58-96`). Only `_DOC_EXTENSIONS` (`.md .mdx .rst .txt .pdf .html .htm .docx .xlsx`) are catalogued (`discovery.py:43-55`). `--docs` roots are walked by `walk_doc_files` (`build/common.py:55-76`). PDF and office text is extracted on demand (`refs.py:209-233`, `detect.py:166-251`).

The catalog also feeds `PROJECT.md`. `generate_project_md` prefers the highest-confidence non-`low` README's first paragraph for the description. It appends an "Existing documentation" section (`output/docs.py:128-200`, `_render_doc_section` `:258-296`).

## Contracts

Public surface (`__init__.py:11-33`):

- `build_doc_catalog(doc_paths: Iterable[Path], *, repo_root: Path, symbol_names: frozenset[str], file_paths: frozenset[str], newest_code_mtime: Optional[float], extra_doc_roots: Sequence[Path] = (), default_discovery_used: bool = True, extra_names: frozenset[str] = frozenset(), now: Optional[datetime] = None) -> DocCatalog` (`catalog.py:98-196`).
- `discover_default_doc_paths(repo_root: Path) -> list[Path]` (`discovery.py:58-96`).
- `harvest_json_keys(json_paths: Iterable[Path], *, limit: int = 5000) -> frozenset[str]` (`keys.py:15-46`).
- `extract_code_refs(text: str) -> tuple[str, ...]` (`refs.py:269-283`).
- `find_broken_refs(refs: Sequence[str], *, symbol_names: frozenset[str], file_paths: frozenset[str], extra_names: frozenset[str] = frozenset()) -> tuple[str, ...]` (`refs.py:286-307`).
- `looks_like_code_ref(token: str) -> bool` (`refs.py:163-196`).
- `read_catalog(context_dir: Path) -> Optional[DocCatalog]` (`readers.py:11-17`).
- `write_catalog(context_dir: Path, catalog: DocCatalog) -> tuple[Path, Path]` (`writers.py:21-33`).
- `DocCatalog` / `DocEntry` frozen dataclasses with `to_dict` / `from_dict` round-trip (`models.py:15-109`).
- `DocConfidence(str, Enum)` with `__str__ = str.__str__`. Under f-strings on Python 3.11+, the member renders as `"low"`, never `DocConfidence.LOW` (`enums.py:13-28`).
- `context/enums.py` also carries the codebase-scan alphabets. They share `DocConfidence`'s `__str__ = str.__str__` pin for the same reason.
  - `ScanNodeKind`: `entry cron agent model tool service store external`.
  - `ScanEdgeKind`: `calls reads writes triggers`.
  - `ScanEvidence`: `EXTRACTED INFERRED`. Per-node provenance: kept verbatim from the deterministic seed, or added or reshaped by the authoring council stage (`enums.py:71-83`).
  - `ScanViolationSeverity`: `error warning`. Whether a `scan-check` violation flips the exit code or is reported only (`enums.py:86-98`).
  - These are closed sets. The scan viewer maps a kind to a column, color, and glyph without special-casing. An unknown kind is a validation error, not an unstyled box.
- `output/docs.py`'s artifact catalog describes `features/graph.json` as the curated codebase scan. It describes `features/graph.html` as its self-contained viewer: open directly, no server, no network.

## Examples

- `find_broken_refs` accepts a ref when any one rule matches (`refs.py:310-345`). Order does not change the verdict:
  - `_FRAMEWORK_WHITELIST` (Claude Code tools, hook events, `.context/` artifact names, dummyindex schema fields, `refs.py:44-160`)
  - exact file path, or sub-path suffix (`api/users.py` matches `src/api/users.py`)
  - file basename
  - normalized symbol (strips `()` / leading `.`) in `symbol_names` or caller `extra_names`
  - dotted tail (`parser.parse_body` matches when `parse_body` is known)
- `extract_code_refs` strips fenced ```` ``` ```` blocks first, then keeps only backticked tokens passing `looks_like_code_ref`. Accepted shapes: file-path, dotted, call, snake_case, CamelCase. It rejects prose-whitelist words and any token with a space (`refs.py:269-283`, `163-196`).
- `_classify_confidence(0.50, "recent", broken_count=5) → low`; `_classify_confidence(0.0, "fresh", broken_count=0) → high`; `_classify_confidence(1.0, "recent", broken_count=1) → medium` (tiny-doc floor) (`catalog.py:65-88`).
