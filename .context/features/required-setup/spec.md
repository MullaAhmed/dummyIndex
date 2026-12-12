# Required-setup manifest and gate — spec

`confidence: INFERRED`

## Intent

A repo commits `.context/config.toml` to declare the setup that every dev needs. The file names a minimum CLI version, Claude plugins, dummyindex skills, and native agent adapters. The code reads the file, checks the local machine against it, and repairs what it can. It warns on each prompt while a requirement stays unmet. It never blocks a prompt. Extras on a machine are allowed and never produce a row.

## User-visible behavior

### Manifest (`config.toml`)

The file holds `schema_version` (now `1`), `[dummyindex] min_version`, `[[plugins]]` (`id`, `version`), `[[skills]]` (`name`, `from`), and `[equipment] require_native_adapters` (`dummyindex/context/domains/requirements/toml_io.py:86-147`). A version constraint is `>=X` or `==X`. The `~=` form is invalid (`dummyindex/context/domains/requirements/toml_io.py:49-54`). A skill `from` is `dummyindex`, `project`, or `plugin:<id>` (`dummyindex/context/domains/requirements/toml_io.py:57-65`). Unknown keys are kept as `extra`. A duplicate plugin id, a duplicate skill name, or a newer schema is an error.

The first file is seeded from the `wired` ledger. Each plugin becomes a `>=` constraint from its pin, and an unreadable pin is dropped. Family skills are listed only when Claude hooks are wired. `min_version` is the CLI version when it is a release. `require_native_adapters` follows whether Claude hooks are wired (`dummyindex/context/domains/requirements/seed.py:24-69`). Onboarding, install, and `context upgrade` seed it once and never overwrite it (`dummyindex/context/build/context_upgrade.py:405-437`).

Writes edit only the lines that change, so hand-written comments survive. A write that would not yield the requested state is refused, and nothing is written (`dummyindex/context/domains/requirements/toml_io.py:430-452`). Unknown keys, `schema_version`, and a skill `from` cannot change in place (`dummyindex/context/domains/requirements/toml_io.py:381-427`).

### `requirements check [--json] [--root DIR]`

It prints one row per requirement (`dummyindex/context/cli/requirements.py:125-177`). A row status is `satisfied`, `missing`, `version-mismatch`, `unknown`, or `invalid`. Exit code is `3` when any row is `missing` or `version-mismatch`, else `0`. Those two statuses form `UNMET_STATUSES` (`dummyindex/context/domains/requirements/check.py:34`, `dummyindex/context/domains/requirements/check.py:62-64`). A missing file prints a note and exits `0`. An invalid file is one `invalid` row and exits `0`.

Row sources (`dummyindex/context/domains/requirements/check.py:37-59`):
- **CLI.** `min_version` against the running version. A non-release build is `unknown`, never a gap (`dummyindex/context/domains/requirements/check.py:67-86`).
- **Plugin.** It must be enabled in project or user settings and installed for the project. A `version` constraint is compared with the recorded version. An explicit `false` is `missing` with "disabled by you" (`dummyindex/context/domains/requirements/check.py:97-132`).
- **Skill.** Origin `plugin` reuses the plugin row. Origin `project` needs a `SKILL.md` under `.claude/skills` or `.agents/skills`. Origin `dummyindex` compares the Claude skill-family stamp with `min_version` (`dummyindex/context/domains/requirements/check.py:135-189`).
- **Equipment.** With `require_native_adapters`, each non-task item in `equipment.json` needs its native adapter file (`dummyindex/context/domains/requirements/check.py:192-220`).

### `requirements sync [--yes] [--local-only]`

Sync only adds or restores. It never deletes extras and never overrides an explicit `enabledPlugins: false` (`dummyindex/context/domains/requirements/sync.py:65-133`). It rewrites missing native adapters from `equipment.json`. A foreign, edited, or symlinked adapter is kept and reported (`dummyindex/context/domains/requirements/sync.py:136-175`). It runs the skill-family install when the stamp is missing or below `min_version` (`dummyindex/context/domains/requirements/sync.py:178-181`). Without `--local-only`, it then installs each missing plugin.

A plugin install needs a trusted `(marketplace, repo)` pair from code, never from `config.toml`. An untrusted plugin needs `--yes` or a TTY confirmation. Without either, it is skipped and listed (`dummyindex/context/domains/requirements/sync.py:191-276`, `dummyindex/context/domains/requirements/sync.py:307-314`). Plugin and marketplace names are checked before they reach argv. The exit code is `1` when any step errored (`dummyindex/context/cli/requirements.py:203-253`).

### `requirements gate` and `bypass`

The `UserPromptSubmit` hook runs `gate` and is warn-only. A `missing` or `version-mismatch` row gives a `systemMessage` for the user and `additionalContext` for the model. An `unknown` row stays silent. Prompts that start with `/dummyindex`, `/plugin`, `/clear`, or `/exit` pass silently (`dummyindex/context/domains/requirements/gate.py:26`, `dummyindex/context/domains/requirements/gate.py:41-47`). An invalid file or an internal error passes the prompt with a short warning (`dummyindex/context/domains/requirements/gate.py:83-128`). A CLI error exits `0` and prints nothing (`dummyindex/context/cli/requirements.py:268-291`).

`DUMMYINDEX_ALLOW_UNMET_REQUIREMENTS=1` mutes the warning. So does `requirements bypass --hours N` with `N` from 1 to 24. It writes an expiring file under `.context/cache/` (`dummyindex/context/domains/requirements/gate.py:50-73`, `dummyindex/context/cli/requirements.py:294-322`). When every row is satisfied, the gate writes `ok <cli_version>` to `.context/cache/requirements.ok` as a fast-path marker (`dummyindex/context/domains/requirements/gate.py:76-80`).

### Hooks

`install_requirements_hooks` writes two Claude hooks marked with `DUMMYINDEX_REQUIREMENTS` (`dummyindex/context/hooks_requirements.py:140-162`). The gate hook exits when no `config.toml` exists. It skips the CLI while the marker names the baked CLI version and is newer than every input file. The inputs include both skill-family stamp files. It warns with the install command when the CLI is absent. Otherwise it runs `requirements gate || exit 0` (`dummyindex/context/hooks_requirements.py:48-86`).

The `SessionStart` hook reads the stamp in `.context/meta.json`. When it differs from the CLI version baked into the hook, it runs `context upgrade --if-stale`. It prints a banner on failure. Then it runs `requirements sync --local-only` (`dummyindex/context/hooks_requirements.py:96-113`). The global variant defers to a project that carries the sentinel (`dummyindex/context/hooks_requirements.py:42-46`). `uninstall_requirements_hooks` removes only sentinel entries.

## Contracts

- `read_requirements(path) -> Requirements | None` returns `None` for an absent file. It raises `RequirementsError` on bad TOML, bad values, or a newer schema (`dummyindex/context/domains/requirements/toml_io.py:161-168`).
- `write_requirements(path, req) -> None` creates the file or edits it line by line (`dummyindex/context/domains/requirements/toml_io.py:430-452`).
- `seed_requirements(wired, *, default_plugins_enabled, cli_version, claude_wired) -> Requirements` is pure (`dummyindex/context/domains/requirements/seed.py:39-69`).
- `check_requirements(project_root, requirements, *, claude_config_dir, family_stamp, cli_version) -> tuple[RequirementRow, ...]` only reads (`dummyindex/context/domains/requirements/check.py:37-59`).
- `sync_requirements(project_root, requirements, *, approve, local_only, runner, confirm, claude_config_dir, family_stamp) -> SyncReport` (`dummyindex/context/domains/requirements/sync.py:65-133`).
- `run_gate(project_root, stdin_text, *, claude_config_dir, family_stamp, cli_version, env, now=None) -> str` returns hook JSON or `""` (`dummyindex/context/domains/requirements/gate.py:83-128`).
- `Requirements`, `PluginRequirement`, `SkillRequirement`, and `RequirementRow` are frozen dataclasses (`dummyindex/context/domains/requirements/models.py:19-51`). The closed alphabets are in `dummyindex/context/domains/requirements/enums.py:8-26`.
- `config.read_config` overlays the toml plugins and non-family skills onto `wired` (`dummyindex/context/domains/config.py:502-519`).

## Examples

```toml
schema_version = 1

[dummyindex]
min_version = "0.39.0"

[[plugins]]
id = "superpowers@claude-plugins-official"
version = ">=5.0.0"

[[skills]]
name = "dummyindex"
from = "dummyindex"

[equipment]
require_native_adapters = true
```

A dev with CLI `0.38.0` sends a prompt. The gate returns a warning that lists `dummyindex is version-mismatch: CLI 0.38.0 is below min_version 0.39.0`. The prompt still runs (`dummyindex/context/domains/requirements/gate.py:153-168`).
