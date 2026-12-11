## Data integrity

- **Determinism holds.** Rows sort on `(rel_path, line)` (`dummyindex/context/domains/debt/harvest.py:46`). The line number is unique in a file, so the key is a total order. `to_dict()` emits a fixed key order (`dummyindex/context/domains/debt/models.py:31-39,56-61`). A rerun on an unchanged tree is byte-identical (`tests/context/cli/test_debt_cli.py:176`). No concern.

- **An out-of-tree `.py` file drops with no signal.** `_rel_or_none` returns `None` for a path outside the root (`dummyindex/context/drift.py:529-534`). The harvester skips it (`dummyindex/context/domains/debt/harvest.py:35-37`). `harvest_debt` passes no extra roots to `detect()`, so no caller reaches this path today (`dummyindex/context/domains/debt/harvest.py:27`). Flag it if the surface widens.

- **The marker token comes from a character-set strip.** `prefix.strip("# :").upper()` turns `# TODO:` into `TODO` (`dummyindex/context/domains/debt/harvest.py:83`). `str.strip` treats its argument as a set of characters. A future prefix that holds those characters inside the word would break the token. The tuple holds four fixed prefixes today (`dummyindex/context/pipeline/extract/python_rationale.py:19`). Risk is low. Fix: map each prefix to its token.

- **A string line that starts with a prefix counts as a marker.** The guard is `stripped.startswith(prefix)` (`dummyindex/context/domains/debt/harvest.py:70`). A line inside a multi-line string that begins with `# TODO:` matches. A token in the middle of a line does not (`tests/context/domains/debt/test_harvest.py:145`). The harvester keeps no state across lines, so it cannot tell the two cases apart. The risk is a rare false positive.

- **The `; upgrade:` split is safe.** The split uses the first separator, so a trigger that holds the text again stays whole (`dummyindex/context/domains/debt/harvest.py:86-90`). An empty trigger becomes a no-trigger row (`dummyindex/context/domains/debt/harvest.py:99-100`). The invariant `no_trigger == (trigger is None)` holds. No concern.

- **The write path is atomic.** `_persist` creates the dir and writes through `write_text_atomic` (`dummyindex/context/cli/debt.py:113-116`). A failure reaches the user and is not swallowed. No concern.

## Security

- **The surface is small.** The harvest reads `.py` files that the host already trusts. The one write goes to the fixed path `.context/debt.md` (`dummyindex/context/cli/debt.py:18,115-116`). The feature has no network call, no shell, and no eval.

- **Symlinks stay out, by default.** `detect()` excludes linked paths unless the caller sets `follow_symlinks` (`dummyindex/context/pipeline/io/detect.py:457,527-536`). The harvester takes the default and does not pin it (`dummyindex/context/domains/debt/harvest.py:27`). A later change that passes `follow_symlinks=True` would walk linked trees. Risk is low. Fix: pass `follow_symlinks=False` at the call site.

- **No absolute path leaks.** Every row is repo-relative POSIX (`dummyindex/context/drift.py:529-534`). The renderer prints only `row.rel_path` (`dummyindex/context/cli/debt.py:92`). The unknown-flag error echoes the raw argv to stderr and never to the file (`dummyindex/context/cli/debt.py:38-43`).

- **LOW: marker text is written to markdown unescaped.** `_render_row` inserts `ceiling` and `trigger` as they are (`dummyindex/context/cli/debt.py:91-95`). A comment can hold markdown links, headings, or HTML. The path of the sink is fixed, and the marker text cannot change it. The author already has commit access. The risk appears only if a viewer later renders `debt.md` with active HTML. Fix: wrap the text in inline code or escape it.

- **LOW: a huge file is read whole.** `read_text` loads the full file with no size cap (`dummyindex/context/domains/debt/harvest.py:39`). The except clause catches `OSError` and `UnicodeDecodeError`, and a `MemoryError` passes through (`dummyindex/context/domains/debt/harvest.py:40`). The scan is one linear pass with no regex, so no backtracking risk exists. The input is the host's own tree. Fix: skip files over a size cap.

## Product surface

- **A clean repo has no tally line.** The empty ledger prints only the no-debt message (`dummyindex/context/cli/debt.py:65-66`). A non-empty run ends with `N markers, M with no trigger.` (`dummyindex/context/cli/debt.py:79-80`). A script that keys on the tally line passes a clean repo by absence. Fix: print `0 markers, 0 with no trigger.` in both cases.

- **`--write` gives no success line.** The command writes the file and then prints the same ledger as a plain run (`dummyindex/context/cli/debt.py:51-54`). Nothing names the file. The user must check the path by hand.

- **`--write --json` splits the formats.** Stdout is JSON and the file is markdown (`dummyindex/context/cli/debt.py:48-54`). The help text does not say so (`dummyindex/context/cli/help.py:300-308`). A user who wants JSON on disk gets markdown with no warning.

- **The tally does not explain "no trigger".** The output shows `12 markers, 9 with no trigger.` with no hint that the 9 need action. It gives no sample of the `# DEBT: ...; upgrade: ...` syntax. Triggered and no-trigger rows interleave in line order (`dummyindex/context/cli/debt.py:70-77`), so the risky subset cannot be skimmed.

- **The "Python only" scope shows in the clean message only.** The empty ledger says "Python source" (`dummyindex/context/cli/debt.py:66`). The populated header is `# debt ledger` with no qualifier (`dummyindex/context/cli/debt.py:68`). A low count on a JS-heavy repo reads as clean and not as unscanned.

- **The `[path]` argument does not narrow the scan.** A relative path under the working directory resolves to the enclosing repo (`dummyindex/context/cli/common.py:31-36`). `debt src/` therefore harvests the whole repo. The help line lists `[path]` and implies a scope (`dummyindex/context/cli/help.py:300`). The header never says which root was scanned (`dummyindex/context/cli/debt.py:45,68`).

- **An unknown flag prints the raw list.** The error dumps the leftover arguments and no usage line (`dummyindex/context/cli/debt.py:38-43`). No `debt --help` sub-help exists. The drift output has no pointer to this command.
