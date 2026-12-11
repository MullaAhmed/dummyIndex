# reality-check — spec

`confidence: INFERRED`

## Intent

Fact-check a feature's curated prose docs against the extraction backbone and the source on disk. After the council writes docs, the prose drifts from the code. The checker re-reads the docs and pulls out concrete claims. A claim is a call relation, a `path:line` citation or line range, or "class X has method Y". Each claim gets a verdict: `verified`, `contradicted`, or `ambiguous`. A contradiction can demote the feature `confidence` to `AMBIGUOUS`. A later clean run restores it.

`plan.md` and `concerns.md` carry all claim kinds. `spec.md` is intent prose, so the checker reads only its `path:N` and `path:N-M` citations (`extract.py:13-16`, `verify.py:88-96`). The legacy essay docs are still read (`extract.py:19-27`).

The cardinal rule: **absence is not proof of falsehood when the referent lives outside the repo.** A token rooted in stdlib or third-party code is `ambiguous`, never `contradicted` (`verify.py:280-302`). A basename that matches several files is `ambiguous` too (`verify.py:253-261`). The checker fact-checks grounding only. It never judges semantic or behavioral claims.

## Trust boundary

Docs, their citations, `meta.json["root"]`, and the `--feature` id are untrusted input. Four guards apply:

- **Path confinement.** Every concrete-path branch of `_resolve_cited_path` goes through `_confine` and `resolve_under_root` (`verify.py:238-255,264-277`). A path that resolves outside the root is `contradicted`, and the checker never opens it. The cases are an absolute path, a `../` escape, and a symlink whose real path leaves the tree. An in-root symlink stays valid.
- **Trusted repo root.** `_trusted_repo_root` accepts the `meta.json` root only when it resolves to the parent of `.context/` or to the git toplevel. Any other value, such as a poisoned `"/"`, falls back to the git toplevel. With no toplevel, the parent of `.context/` is the root (`verify.py:483-508`).
- **Read-target guard.** The resolved file must pass `is_safe_read_target` with a 16 MiB cap before the line count (`verify.py:35,196-202`). A symlink, a non-regular file, or an oversize file is `ambiguous`.
- **Feature-id guard.** An id with `/`, `\`, `..`, or NUL is rejected at the CLI (`cli/reality_check.py:52-62`) and in the verifier (`verify.py:39-54`).

## User-visible behavior

`dummyindex context reality-check --feature <id> [--json] [--demote]` (`cli/reality_check.py:11-101`).

- A missing `--feature` exits 2 with `--feature <id> is required` (`cli/reality_check.py:45-51`).
- An unsafe id exits 2 with `error: invalid --feature` before any read or write (`cli/reality_check.py:52-62`).
- A missing `.context/` exits 2 and says to run `dummyindex ingest` (`cli/reality_check.py:64-71`). An unknown feature folder exits 2 (`cli/reality_check.py:73-77`).
- The CLI always writes `features/<id>/_reality-check.json` and `_reality-check.md` (`cli/reality_check.py:79-80`).
- `--json` prints the report dict. Otherwise the CLI prints the markdown (`cli/reality_check.py:97-100`).
- `--demote` demotes on a contradiction and promotes on a clean report (`cli/reality_check.py:82-87`). It then prints one line to stderr: `demoted <prior>→AMBIGUOUS`, `restored AMBIGUOUS→<value>`, or `unchanged` (`cli/reality_check.py:91-95`).
- The exit code is the signal. It is 1 when any claim is contradicted, else 0 (`cli/reality_check.py:101`). Ambiguous claims do not change it.

## Contracts

The package re-exports the public surface (`dummyindex/context/domains/reality_check/__init__.py:42-87`). The import path `dummyindex.context.domains.reality_check` is stable.

- `reality_check_feature(context_dir, feature_id) -> RealityReport` (`verify.py:57-114`) runs extract, verify, and summarize. It raises `FileNotFoundError` for a missing folder and `ValueError` for an unsafe id.
- `write_report(feat_dir, report) -> tuple[Path, Path]` (`render.py:13-23`) writes both files with `write_text_atomic`. The JSON uses `sort_keys=True`.
- `render_report_md(report) -> str` (`render.py:26-64`) returns the human summary.
- `demote_feature_on_contradiction(features_dir, report) -> ConfidenceTransition | None` (`confidence.py:47-91`) sets `AMBIGUOUS` and stashes a valid prior value under `confidence_demoted_from`. It mirrors INDEX.json. An already-`AMBIGUOUS` feature returns `None`.
- `promote_feature_on_clean(features_dir, report)` (`confidence.py:94-135`) is the inverse. It needs a clean report, an `AMBIGUOUS` feature, and a valid stash. Anything else returns `None`.
- `ConfidenceTransition(kind, from_value, to_value)` (`confidence.py:34-44`). `kind` is `demoted` or `restored` (`confidence.py:30-31`). `from_value` is `None` when `feature.json` had no prior value.
- `Claim` and `RealityReport` are frozen dataclasses with `to_dict()` (`models.py:11-56`). `has_contradictions` is true when `contradicted > 0` (`models.py:43-45`).
- `SCHEMA_VERSION = 1` (`models.py:8`) and `DEMOTED_FROM_KEY` (`confidence.py:23`) are the two constants.

**Two-file confidence write** (`confidence.py:138-169`). The writer stages INDEX.json to a `.tmp` file first (`confidence.py:154`). Then it stages `feature.json`. Then it replaces both back to back. A raise before the first replace leaves both files unchanged, so the stash is never lost. The write is best effort and not crash-atomic. A crash between the two replaces leaves INDEX.json one transition behind. The function returns `matched`. It is false when no INDEX entry has the feature id (`confidence.py:189-193`).

## Examples

- **Call.** `` `A` calls `B` `` is `verified` when both names are symbols and a `calls` or `uses` edge exists. Both names with no edge give `ambiguous` (`verify.py:130-163`).
- **Line.** A citation of line 3 is `verified` when the file has at least 3 lines. The checker does not read the content (`verify.py:176-217`).
- **Range.** A citation of lines 2-4 is `verified` when the end is inside the file. A range past the end, or a backward range, is `contradicted` (`verify.py:207-216`, `test_line_citations.py:70-81`).
- **Spec citation.** A `spec.md` citation past the end of a file is `contradicted`. A `calls` claim in `spec.md` is ignored (`test_line_citations.py:48-67`).
- **Has method.** `` `Claim` has method `to_dict` `` is `verified` when both names exist anywhere in the map (`verify.py:165-174`).
- **External.** `` `x` uses `os.environ` `` is `ambiguous`, because `os` is not a repo module (`verify.py:142-150`).
- **Path resolution.** The order is `map/files.json`, the literal path under the root, a bare name in the feature docs, then a unique basename (`verify.py:238-261`). A unique hit in the feature `files` list breaks a basename tie.
