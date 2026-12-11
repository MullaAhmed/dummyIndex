# Required-setup manifest and gate — plan

`confidence: INFERRED`

## Bounded context

This feature owns one committed file, `.context/config.toml`, and the checks around it. The domain package holds the model, the TOML I/O, seeding, the check, the sync, and the gate. A thin CLI and one hook module wrap it. The package never writes `config.json`. Other features call in through four seams: seed, overlay, hooks, and the verbs (`dummyindex/context/domains/requirements/__init__.py:1-79`).

## Where it lives

- `dummyindex/context/domains/requirements/` is the domain. `models.py` and `enums.py` hold frozen data and closed alphabets. `toml_io.py` reads, renders, and line-edits the file (`dummyindex/context/domains/requirements/toml_io.py:86-458`).
- `check.py` is pure reads. It maps each requirement to a `RequirementRow` (`dummyindex/context/domains/requirements/check.py:35-57`).
- `sync.py` repairs local state and installs plugins (`dummyindex/context/domains/requirements/sync.py:65-133`).
- `gate.py` decides one prompt and owns the bypass and marker files (`dummyindex/context/domains/requirements/gate.py:40-126`).
- `dummyindex/context/cli/requirements.py` is wire-only. It resolves the root and reads the Claude config dir, the skill stamp, and the CLI version. Then it calls the domain (`dummyindex/context/cli/requirements.py:31-322`).
- `dummyindex/context/hooks_requirements.py` renders the two shell hooks and installs them by sentinel (`dummyindex/context/hooks_requirements.py:132-161`).

## Architecture

The domain is a pipeline over one immutable `Requirements` value. `read_requirements` parses and validates. `check_requirements` turns it into rows. `gate_decision` and `_unmet_warning` turn rows into a message. `sync_requirements` acts on the same value. Each stage takes its inputs as arguments, so tests can use a temp dir.

The CLI imports domain code inside each verb. The `gate` verb runs on every prompt and must start fast (`dummyindex/context/cli/requirements.py:1-8`).

## Patterns

- **Fail-open gate.** Every error path in the gate passes the prompt. The shell hook adds `|| exit 0`, and the CLI verb catches all exceptions (`dummyindex/context/domains/requirements/gate.py:119-123`, `dummyindex/context/hooks_requirements.py:81`, `dummyindex/context/cli/requirements.py:286-288`).
- **Fast-path marker.** A shell test of file mtimes against `requirements.ok` skips the Python start-up while nothing changed (`dummyindex/context/hooks_requirements.py:48-67`).
- **Line-level edit with a post-check.** Writes change only the target lines. The edited text is parsed again and compared with the requested state before it lands (`dummyindex/context/domains/requirements/toml_io.py:430-458`).
- **Unknown-key preservation.** Unknown keys ride in `extra` tuples and survive a round trip (`dummyindex/context/domains/requirements/models.py:1-6`, `dummyindex/context/domains/requirements/toml_io.py:214-232`).
- **Trust from code.** Sync trusts a plugin only when its `(marketplace, repo)` pair is in `DEFAULT_PLUGINS` or a trusted seed marketplace (`dummyindex/context/domains/requirements/sync.py:307-314`).
- **One verdict for check and sync.** Sync reuses the check rules for the family stamp and plugin versions (`dummyindex/context/domains/requirements/sync.py:178-181`, `dummyindex/context/domains/requirements/sync.py:293-304`).

## Dependencies

Upstream, the domain reads `claude_settings`, `claude_plugins`, `default_plugins`, `versioning`, the equip manifest and adapter writer, and `shared.atomic_io` (`dummyindex/context/domains/requirements/check.py:12-26`, `dummyindex/context/domains/requirements/sync.py:14-44`). `seed.py` also reads the sibling-skill list (`dummyindex/context/domains/requirements/seed.py:8-20`).

Downstream, four callers use it. `config.read_config` overlays the plugins onto `wired`, and `upsert_toml_wired` writes plugins back (`dummyindex/context/domains/config.py:501-574`). `seed_config_toml` creates the first file during upgrade, onboarding, and default install (`dummyindex/context/build/context_upgrade.py:384-416`, `dummyindex/context/cli/onboard.py:34-47`, `dummyindex/context/installer/install/project_init.py:263-273`). `hooks.install` and the installer write the hooks (`dummyindex/context/hooks.py:517`, `dummyindex/context/installer/install/orchestrate.py:377-385`). The CLI dispatch table routes the verb (`dummyindex/context/cli/__init__.py:163`).

## Data model

- `Requirements` holds `schema_version`, `min_version`, `plugins`, `skills`, `require_native_adapters`, and three `extra` tuples (`dummyindex/context/domains/requirements/models.py:33-42`).
- `RequirementRow` holds `kind`, `name`, `status`, `reason`, and `fix` (`dummyindex/context/domains/requirements/models.py:45-51`).
- Status values: `satisfied`, `missing`, `version-mismatch`, `unknown`, `invalid` (`dummyindex/context/domains/requirements/enums.py:8-13`).
- Paths: `.context/config.toml`, `.context/cache/requirements-bypass.json`, `.context/cache/requirements.ok` (`dummyindex/context/domains/requirements/constants.py:3-7`). The cache files are gitignored.

## Key decisions

- **Warn, never block.** A gate that blocks would lock a dev out of the very prompt that could fix the setup. The commit `483c0d6` made the gate warn only. The gate still warns for `unknown` rows, and `check` does not fail on them (`dummyindex/context/domains/requirements/gate.py:45`, `dummyindex/context/domains/requirements/check.py:60-63`).
- **Extras are allowed.** The manifest is a floor. A repo never produces a row for something it did not declare (`dummyindex/context/domains/requirements/check.py:43`).
- **A dev's explicit `false` always wins.** Check reports it, and sync skips it (`dummyindex/context/domains/requirements/check.py:109-112`, `dummyindex/context/domains/requirements/sync.py:236-238`).
- **Repair stays local at session start.** The `SessionStart` hook runs `sync --local-only`. Plugin installs need an explicit run (`dummyindex/context/hooks_requirements.py:106-107`).
- **The toml owns plugins once it exists.** The JSON ledger is a seed source and a fallback (`dummyindex/context/domains/config.py:501-518`).

## Open questions

- Whether the family skill rows should be seeded when no Claude hook is wired. See `concerns.md`.
- Whether `min_version` should follow the newest dev CLI. Seeding pins it to the CLI that wrote the file (`dummyindex/context/domains/requirements/seed.py:35-36`).
