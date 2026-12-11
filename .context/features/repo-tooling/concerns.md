## Data integrity

Lens: version, tag and changelog integrity in the release script, plus test-fixture isolation. There is no database. The durable artifacts are `pyproject.toml`, `CHANGELOG.md` and the tag stream.

- **The version source and the tag stream can drift apart.** `next_version` increments the version in `pyproject.toml` (`scripts/release.py:152-159`, `:217-222`). `last_tag` picks the commit range from the `v*` tags (`scripts/release.py:254-261`). Nothing checks that the two agree. A tag that was pushed while the version commit was lost gives a wrong or duplicate version. The tag and GitHub Release are irreversible. Fix: assert that `read_current_version()` equals the last stable tag before the bump.
- **The mutating path is not idempotent.** A second run over the same commit range bumps again from the current version. On the stable channel it prepends a second `CHANGELOG.md` entry (`scripts/release.py:237-245`, `:318-322`). On the beta channel a re-run after the tag push cuts another beta for the same commits (`scripts/release.py:162-172`, `:310-317`). The exactly-once guarantee lives in the workflow, and this module does not assert it.
- **`next_version` accepts only a plain numeric version.** `int(p)` on `current.split(".")` raises on a suffix such as `0.38.0b1` (`scripts/release.py:154`). The failure is loud and correct. No test pins it. A beta-bumped `pyproject.toml` that reaches `main` would stop every release.
- **The CHANGELOG title check is exact.** `prepend_changelog` adds a new `# Changelog` title when the first line does not start with that text. A differently worded title then stays below it (`scripts/release.py:242-245`). Cosmetic. The old entries stay.

## Security

Adversarial lens: a hostile commit author, and a hostile cloned repo that ships a `.context/cache/` file.

- **LOW-MED: the statusline prints the badge file without sanitizing it.** `statusline.ps1` reads `.context/cache/freshness-badge` and calls `Write-Host -NoNewline` on it (`dummyindex/skills/statusline/statusline.ps1:17-18`). The bash twin runs `cat` (`dummyindex/skills/statusline/statusline.sh:16`). The cache is gitignored scratch. `compute_badge` writes a short ASCII label such as `[ctx: 2 edited]` (`dummyindex/context/drift.py:84-89`). A cloned or unzipped repo can carry a crafted file, and its ANSI or OSC escape bytes reach the terminal. There is no code execution. Fix: strip bytes below 0x20 and 0x7f, and cap the length.
- **LOW: both statuslines resolve the cache path from the working directory.** The path is relative (`statusline.ps1:17`, `statusline.sh:16`). The prompt directory chooses which repo's badge appears. The Python path uses `resolve_context_root` (`dummyindex/context/cli/plan_update.py:52`). The shell twins skip it.
- **LOW, no shell injection: the release script trusts commit text.** `_git` passes a list to `subprocess.run` and never uses a shell (`scripts/release.py:248-251`). Commit subjects reach `CHANGELOG.md` and `release-notes.md` unescaped (`scripts/release.py:184-211`). The risk is content spoofing in the notes.
- **LOW, latent: `emit_output` has no newline guard.** It writes `key=value` lines to `$GITHUB_OUTPUT` (`scripts/release.py:283-289`). Today `released`, `version` and `channel` are machine values. A value taken from a commit would let a newline forge an output key. Fix: reject a newline in a value.

## Product surface

- **There is no dry run.** `main` parses only `--channel` (`scripts/release.py:292-295`). It always writes `pyproject.toml`, the notes and, on the stable channel, the CHANGELOG. The pure core could back a `--dry-run` that prints the bump and the notes. A maintainer who asks why CI cut a minor must read the commits by eye.
- **Every releasable push ships.** A push to `main` cuts a stable release, and a push to `development` cuts a beta that still reaches PyPI (`.github/workflows/release.yml:20-28`). No approval gate exists. The script does not say so, and a contributor reading it alone will not learn that a `feat:` commit ships.
- **A skipped release is opaque.** The only output is `No releasable commits since <tag> — skipping.` (`scripts/release.py:304`). It does not list the subjects it saw. Diagnosing "I pushed a feat and nothing shipped" means reading `git log`.
- **`sample_repo` has no manifest.** The fixture folder has no README and no list of what each file exercises. `usage_corpus` documents its cases in its docstring (`tests/context/usage/conftest.py:1-8`). A contributor who adds an extractor case must grep the consumers.
- **Statusline wiring is copy-paste only.** The setup is a comment with a placeholder path (`dummyindex/skills/statusline/statusline.ps1:13-14`). No `dummyindex` command prints the absolute path to wire.
- **The import guard is one large file.** `tests/test_import_boundaries.py` holds every layering rule in a single scan, and a failure reports a rule id. The file has no short guide for adding a rule (`tests/test_import_boundaries.py:1-7`).
