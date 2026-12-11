## Data integrity

- **A lagging INDEX.json is not repaired by this feature.** A crash between the two replaces leaves INDEX.json one transition behind (`confidence.py:167-168`). A re-run does not fix it. Demote returns early for an `AMBIGUOUS` feature (`confidence.py:69-70`). Promote returns early for a non-`AMBIGUOUS` feature (`confidence.py:115-116`). Only an index rebuild from `feature.json` heals the row (`indexes.py:84-95`). The risk is low, and the earlier claim that the next run reconciles it was wrong.

- **A stashless `AMBIGUOUS` feature stays stuck.** Suppose `feature.json` is `AMBIGUOUS` with no stash, from a hand edit or a crash. Demote returns at `confidence.py:69-70`. Promote returns at `confidence.py:117-119`. No path restores the feature. Fix: log the state in demote, and give the user a way to clear it.

- **The mirror flips every INDEX row with the id.** `_mirror_confidence_to_index` has no de-dup (`confidence.py:190-193`). Two rows with one `feature_id` both change. The risk is low.

- **The two confidence tests differ in form.** Demote compares the enum member (`confidence.py:69`). Promote compares `.value` (`confidence.py:115`). Both hold only because `ConfidenceLevel` subclasses `str`. Fix: compare `.value` on both sides.

- **Deduplication ignores case.** The key lowercases subject and object (`extract.py:59`). Two citations that differ only in path case merge into one claim. On a case-sensitive checkout these are two files. The risk is low.

- **Claim order is stable.** Claims append per doc in `_CANONICAL_DOCS` order, then `spec.md` last (`verify.py:79-96`). Regexes run in a fixed order (`extract.py:75-88`). The report round-trips for the same input. No concern.

## Security

- **Path confinement holds.** Every concrete-path branch goes through `_confine` and `resolve_under_root` (`verify.py:238-255,264-277`). The tests cover an absolute path, a `../` escape, an escaping symlink, and an in-root symlink (`test_reality_check.py:834-944`). `_FILE_LINE_RE` needs a `.ext` before the colon, so an extensionless path such as `/etc/passwd:1` never becomes a claim (`extract.py:39`, `test_reality_check.py:869-890`). No concern.

- **The repo root is anchored.** A poisoned `meta.json` root of `"/"` falls back to the git toplevel (`verify.py:483-508`). The tests cover the dotted spelling and an unrelated outer repo (`test_reality_check.py:1068-1132`). No concern.

- **MEDIUM: a symlink swap after the check is not closed.** `resolve_under_root` resolves the link (`verify.py:271`). The line count opens the path later (`verify.py:204`). A swap between the two lets the open follow a new target. The checker is a local auditor, so the team accepts the risk. The read guard still caps size and file type (`verify.py:196-202`).

- **A false doc claim can force a demote.** `--demote` flips on `has_contradictions` (`cli/reality_check.py:82-87`, `models.py:43-45`). A doc author can write a false claim to lower the confidence. The CLI prints the delta (`cli/reality_check.py:91-95`), and a clean run reverses it. The risk is acceptable only when the docs are trusted input.

- **The feature id has two guards.** The CLI rejects an unsafe id before any read (`cli/reality_check.py:52-62`). The verifier rejects it too (`verify.py:42-54`). Both tests exist (`test_reality_check.py:947-985`). No concern.

## Product surface

- **A feature with no claims looks clean.** The report says "0 concrete claim(s)" and the exit code is 0 (`render.py:26-38`, `cli/reality_check.py:101`). The caller reads this as fact-checked when nothing was checked. Fix: show a "nothing checkable" headline.

- **Only a narrow grammar is checked.** The four regexes need backticked tokens in rigid shapes (`extract.py:30-43`). Most doc prose is invisible to the checker. The phrase "fact-check the docs" overstates the coverage.

- **A line verdict means the file is long enough.** The checker counts lines and never reads the cited line (`verify.py:203-217`). A range is `verified` when its end is inside the file. A stale range in a long file still passes. `spec.md` citations now share this weakness. Fix: check that a cited symbol appears inside the range.

- **`has_method` has no ownership check.** Both names need to exist anywhere in the map (`verify.py:165-174`). `to_dict` sits on several classes, so a claim that names the wrong class still verifies. A renamed class reads as `contradicted`. With `--demote` that flips the confidence over a naming mismatch.

- **Ambiguous verdicts never gate.** The exit code and the demote branch use `contradicted` only (`models.py:43-45`). External references, missing edges, and basename ties pass like verified claims (`verify.py:145-150,159-163,257-261`).

- **The council skill text is stale.** It says `spec.md` is "not line-checked" and "skipped" (`dummyindex/skills/council/45-reality-check.md:4-5,25-26`). The code checks spec citations (`verify.py:88-96`). Fix the skill text.

- **Other feature docs go unread.** `supporting.md` and `flows/*.md` are not in `_CANONICAL_DOCS` or `_LINE_ONLY_DOCS` (`extract.py:13-27`). Citations in them are never checked.

## Maintainability

- **The trusted root is recomputed for every claim.** `_trusted_repo_root` runs inside the claim loop (`verify.py:110`). Each call resolves paths, walks to the git toplevel, and reads `meta.json` (`verify.py:483-508`). Spec citations add many claims per feature. Fix: compute the root once above the loop.

- **`_git_toplevel` has a dead branch.** Both outcomes of the `resolve_git_dir` test return `candidate` (`verify.py:466-468`). The test has no effect. Fix: drop the `resolve_git_dir` call and its import.

- **The doc read loop is copied.** The `_CANONICAL_DOCS` loop and the `_LINE_ONLY_DOCS` loop differ only in the `kinds` argument (`verify.py:79-96`). Fix: share one reader.
