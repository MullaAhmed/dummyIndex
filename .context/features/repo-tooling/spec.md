# Release & test scaffolding — spec

confidence: INFERRED

## Intent

This is cross-cutting repo plumbing, not a product domain. It lets `dummyindex` *ship and test itself*. It holds a release driver, shared pytest fixtures, a frozen TypeScript fixture, a PowerShell statusline and guard tests. It also holds `EvolveError` and `project_lock` (`context/shared/errors.py`, `guard.py`).

The members share no business logic.

## User-visible behavior

**Release driver (`scripts/release.py`).** CI runs it on a push to `main` or `development`. It reads commits since the last stable `vX.Y.Z` tag. It derives the semver bump from their conventional-commit types, and from a squash-merge body (`scripts/release.py:93-149`, `:254-261`).

It acts only when a release is warranted. On the stable channel it rewrites the `version` line in `pyproject.toml`, prepends a dated section to `CHANGELOG.md` and writes `release-notes.md`. It emits `released`, `version` and `channel` to `$GITHUB_OUTPUT` (`scripts/release.py:292-325`).

`--channel beta` is for `development`. It writes version `X.Y.ZbN` for the tag only, with no CHANGELOG entry. `N` is one past the highest `vX.Y.ZbN` tag. It makes no release when `vX.Y.Z` already shipped. The notes lead with the opt-in `pip install` commands (`scripts/release.py:162-181`).

The irreversible git steps (commit, push, GitHub Release) deliberately live in the workflow, not here. This is so the module stays pure and unit-testable (`scripts/release.py:1-41`).

Version policy mirrors the old release-please config, pre-1.0. `feat`, any breaking change or a subject that names a release as a whole word → minor (breaking stays in 0.x). `fix` → patch. Everything else alone → no release (`scripts/release.py:125-149`).

**Statusline (`dummyindex/skills/statusline/statusline.ps1`).** Per-prompt hot path with no Python.

It echoes the pre-computed freshness badge that the SessionStart hook caches at `.context/cache/freshness-badge`. It reads one gitignored file and never recomputes drift. It prints the badge if the cache exists and nothing otherwise. It exits 0 no matter what, so it cannot crash a user's shell (`dummyindex/skills/statusline/statusline.ps1:11-20`). It is the PowerShell twin of `statusline.sh`. The fallback `dummyindex context statusline` reads the same path.

## Contracts

Shared test scaffolding (the contract every other test module depends on):

- `.gitattributes` keeps shipped shell scripts in LF form.
- Explicit filesystem capability fixtures skip only tests that require unavailable real symlinks or POSIX permission bits. Portable fallback checks remain active.
- `_isolate_user_config`: autouse fixture that sets `HOME` and `USERPROFILE` to a temporary home and clears `CODEX_HOME` and `CLAUDE_CONFIG_DIR` (`tests/conftest.py:11-20`).
- `tmp_repo`: thin alias for pytest's `tmp_path`, for filesystem isolation (`tests/conftest.py:24-25`).
- `_no_real_plugin_install`: autouse fixture that sets `SKIP_INSTALL_ENV=1`, so no test ever shells out to the real `claude` CLI by accident. Unit tests that inject a runner bypass it (`tests/conftest.py:29-35`).
- Filesystem anchors `TESTS_DIR`, `REPO_ROOT`, `FIXTURES_DIR`, `SAMPLE_REPO`:
  import these instead of chaining `Path(__file__).parent.parent`, so deep modules stay correct (`tests/paths.py:11-14`).
- `usage_corpus`: builds a synthetic `~/.claude/projects/` JSONL corpus under `tmp_path/projects` with fixed timestamps and token counts. It covers a cross-file duplicate turn, a `<synthetic>` placeholder, a non-assistant line and subagent turns. It also covers two sessions, projects and days, and a >5h idle gap. Usage tests assert exact counts (`tests/context/usage/conftest.py:51-145`).
- `tests/fixtures/sample_repo/web/app.ts`: frozen TS entry (`WebApp`, `startWebApp`) the extraction pipeline parses. Tests copy it, never mutate it (`tests/fixtures/sample_repo/web/app.ts:3-15`).

Guard tests (executable docs-consistency contracts, all `@pytest.mark.unit`):

- Every `context` subcommand answers `-h`/`--help` with exit 0 and a non-empty usage block naming it. Zero writes to cwd (`tests/context/cli/test_subcommand_help.py:26-49`).
- Top-level `install`/`ingest --help` exit 0 with no side effects (`tests/context/cli/test_subcommand_help.py:155-206`).
- `plan-update` help names `reconcile-stamp --feature <id>` (`tests/context/cli/test_subcommand_help.py:265-273`).
- The shipped `/dummyindex-update` SKILL.md must not reference the non-existent `.context/cache/_meta.json`. It must reference the real `.context/meta.json` (`tests/context/cli/test_update_skill_doc.py:19-30`).
- It must drop the false non-destructive `build_all(bootstrap=True)` claim in favour of "curated"-preservation language (`tests/context/cli/test_update_skill_doc.py:45-53`).
- `tests/test_import_boundaries.py` scans `dummyindex/**/*.py` with `ast`. It enforces the `shared` and `context` layer direction and the top-level layout. It imports each split package in a fresh interpreter.
- `tests/test_home_isolation.py` proves that default user-config paths stay in pytest's temporary directories, also in a child process (`tests/test_home_isolation.py:17-40`).

## Examples

- `decide_bump(["feat: a", "chore: b"], ["", ""]) == "minor"`.
- `next_beta_version("0.38.0", ["v0.37.0"]) == "0.38.0b1"`. It returns `None` once `v0.38.0` is tagged (`tests/test_release_script.py:137-156`).
- A body trailer `BREAKING CHANGE:` also forces minor (`tests/test_release_script.py:67-69`).
- `scripts/release.py` is loaded by file path in tests because `scripts/` is not on `testpaths` (`tests/test_release_script.py:15-18`).

## Third-party attribution (`NOTICE`)

`dummyindex` is MIT (`LICENSE`). The repo-root `NOTICE` carries attribution that a third-party license requires. It holds one entry, for `headroomlabs-ai/headroom` (Apache-2.0). The `dummyindex/context/domains/memory/miner/` module derives from that project's `learn/` technique, with short verbatim spans. A token-overlap check found 43-token runs against `learn/loops.py`, so the entry says "derived from". A future entry names the upstream, its license, the required text and the incorporating module.
