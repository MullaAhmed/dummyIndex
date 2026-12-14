# Release & test scaffolding — plan

confidence: INFERRED

## Where it lives

A pool of 29 files across three trees with **no shared module**. Each is repo or test machinery, not a product feature:

- `scripts/release.py` is the CI release driver. It sits outside `testpaths`, so its test loads it by file path.
- `tests/conftest.py` holds the shared fixtures (`_isolate_user_config`, `tmp_repo`, `_no_real_plugin_install`, `real_symlinks`, `posix_file_modes`).
- `tests/paths.py` holds the importable filesystem anchors.
- `tests/context/usage/conftest.py` builds the synthetic usage corpus (`usage_corpus`).
- `tests/fixtures/sample_repo/web/app.ts` is a frozen TS fixture for the extractor.
- `dummyindex/skills/statusline/statusline.ps1` is the PowerShell statusline hot path.
- Guard tests: `tests/test_release_script.py`, `tests/test_import_boundaries.py`, `tests/test_home_isolation.py`, `tests/context/cli/test_subcommand_help.py` and `tests/context/cli/test_update_skill_doc.py`.
- Package markers: `__init__.py` files under `tests/` and `dummyindex/context/{shared,output}/`. They only make the directories packages.
- `.gitattributes` and `NOTICE` at the repo root.

## What each piece supports

The members do not talk to each other. The honest axis is what each one props up.

| Member | Supports |
| --- | --- |
| `scripts/release.py` | the CI release workflow, the one product-facing surface |
| `conftest.py` and `paths.py` | every other test module |
| `usage_corpus` | the usage-reporting tests only |
| `sample_repo/web/app.ts` | the extraction pipeline tests |
| `statusline.ps1` | the SessionStart freshness surface on Windows |
| guard tests | the CLI dispatcher, the shipped skills and the package layering |

Two sub-groups are cohesive: the **release driver** and the **test backbone** (`conftest` and `paths`). The other members each lean on a different product feature.

## The one boundary worth naming: pure core vs. CI side effects

Pure decision logic stays apart from git and filesystem side effects in `scripts/release.py`. Commit-type parsing, the bump decision, version math, beta numbering and notes rendering are pure (`scripts/release.py:84-211`). The git calls and file writes follow (`scripts/release.py:217-325`). The irreversible steps (commit, push, GitHub Release) live in the **workflow**. That keeps the module unit-testable with plain data.

The channel is one flag. `--channel beta` takes the `development` path in `main` (`scripts/release.py:310-316`). The workflow passes it from the branch name (`.github/workflows/release.yml:52`).

## Data model

None. These members move strings and files: commit subjects, semver triples, changelog text, JSONL lines and paths. `usage_corpus` is the closest thing to an entity, and it is a throwaway `tmp_path` fixture.

## Key decisions

- **Pure core, side effects in CI.** The release module owns no irreversible git step (`scripts/release.py:1-41`).
- **Pre-1.0 bump policy is explicit.** Breaking changes bump minor while the version is 0.x (`scripts/release.py:125-149`).
- **Betas never touch the branch.** The beta version is written for the tag only, and the CHANGELOG stays unchanged, so `development` keeps the stable version (`scripts/release.py:310-317`).
- **Injection over mocking.** The autouse guards and injectable runners keep tests off the real `claude`, `git` and user config (`tests/conftest.py:11-35`).
- **Importable anchors over relative chaining.** `tests/paths.py` centralizes `REPO_ROOT` and `SAMPLE_REPO` (`tests/paths.py:11-14`).
- **Deterministic corpora over recordings.** Fixed timestamps and token counts let usage tests assert exact aggregates (`tests/context/usage/conftest.py:1-8`).
- **Guard tests are executable contracts.** The help guard pins exit 0 and no mutation for every subcommand. The skill-doc guards pin SKILL.md against stale claims. The import guard pins the layer direction (`tests/context/cli/test_subcommand_help.py:26-49`, `tests/context/cli/test_update_skill_doc.py:19-53`, `tests/test_import_boundaries.py:1-7`).
- **The statusline never recomputes.** It reads a cached badge and exits 0 on any error (`dummyindex/skills/statusline/statusline.ps1:11-20`).

## Open questions

The release driver and the test backbone belong here. The other members lean on one product feature each:

- **`usage_corpus`** exists only for usage reporting.
- **`test_update_skill_doc.py`** and **`statusline.ps1`** both concern the freshness surface.
- **`test_subcommand_help.py`** is a contract on the CLI dispatcher.
- **`sample_repo/web/app.ts`** serves the extraction pipeline.

Is the release notes format covered by any test beyond the unit tests, or only checked by eye in CI output?
