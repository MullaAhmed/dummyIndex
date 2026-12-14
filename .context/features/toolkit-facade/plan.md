# GUI toolkit facade — plan

`confidence: INFERRED`

## Bounded context

This feature owns the GUI JSON facade over Claude Code extension config: MCP servers, skills, and plugin toggles. It owns three stores: host config edits, the disabled stash, and the per-terminal bundle. It also owns the install plan.

The domain package `dummyindex/context/domains/toolkit/` holds the logic, and a wire-only CLI wraps it. The equip engine is a different feature. Equip renders a repo toolkit from `.context/`. This facade edits live config on request.

Callers use five names: `resolve_root`, `toolkit_list`, `toolkit_show`, `toolkit_mutate`, and `toolkit_install`. The error type and three closed alphabets complete the surface (`dummyindex/context/domains/toolkit/__init__.py:17-37`).

## Where it lives

- `dummyindex/context/cli/toolkit.py` parses arguments, calls the domain, and prints one JSON document (`dummyindex/context/cli/toolkit.py:106-187`). `dummyindex/__main__.py` routes the `toolkit` token to it (`dummyindex/__main__.py:346-350`). The usage text is in `dummyindex/context/cli/help.py:772-788`.
- `dummyindex/context/domains/toolkit/facade.py:25-206` holds the five entry points. It checks scope, terminal id, and out dir before any disk access.
- `dummyindex/context/domains/toolkit/listing.py:56-106` reads host items and bundle items. It is read-only.
- `dummyindex/context/domains/toolkit/mutate.py:165-572` runs `add`, `remove`, `enable`, and `disable`. One function handles each kind at host scope. A second function handles the terminal bundle.
- `dummyindex/context/domains/toolkit/install.py:217-414` builds a `Plan`, previews it, and applies it by hash.
- `dummyindex/context/domains/toolkit/host.py:34-222` holds `Layout`, JSON read and write, the stash, and the backup session.
- `dummyindex/context/domains/toolkit/bundle.py:42-167` holds the terminal manifest, the generated files, and `launch_args`.
- `dummyindex/context/domains/toolkit/paths.py:23-142` validates names and ids. It also enforces containment.
- `dummyindex/context/domains/toolkit/source.py:38-69` parses the `--source` grammar. `dummyindex/context/domains/toolkit/items.py:27-85` holds the output record. `dummyindex/context/domains/toolkit/constants.py:14-82` and `dummyindex/context/domains/toolkit/errors.py:10-19` hold the alphabets and the error type.
- Tests are in `tests/context/domains/toolkit/` and `tests/context/cli/test_toolkit_cli.py`.

## Architecture

The flow is a short stack: CLI, facade, one of three workers, then storage. The workers are `listing`, `mutate`, and `install`. Storage is `host` for project and user scope, and `bundle` for terminal scope. Every path decision goes through `paths.safe_target` or `paths.read_target`.

Project and user scope share one code path. They differ only by a `Layout` value, which names the files for one scope (`dummyindex/context/domains/toolkit/host.py:80-113`). A terminal request takes a separate path, because the bundle manifest is its only store. `mutate()` picks the target scope, then calls either `_terminal_change` or `_host_change` (`dummyindex/context/domains/toolkit/mutate.py:538-572`).

Each worker returns plain dicts. `ToolkitItem` is the single output record, and `to_dict` fixes the key set (`dummyindex/context/domains/toolkit/items.py:27-65`). The facade adds no logic after the worker returns.

## Patterns

- **Wire-only CLI with an error envelope.** The parser raises instead of printing argparse text. Every failure becomes one JSON document (`dummyindex/context/cli/toolkit.py:38-42`, `dummyindex/context/cli/toolkit.py:165-187`).
- **Validate before touch.** Names, terminal ids, and the source scheme are checked before any read or write (`dummyindex/context/domains/toolkit/paths.py:23-62`).
- **Containment on write, follow on read.** `safe_target` refuses `..`, separators, and any existing component that resolves outside its base. `read_target` refuses traversal but follows links, so a symlinked settings file stays readable (`dummyindex/context/domains/toolkit/paths.py:98-128`).
- **Merge by key with one backup.** A host file is read as an object. One key changes. The whole object is written back atomically after one backup for each run (`dummyindex/context/domains/toolkit/host.py:128-158`, `dummyindex/context/domains/toolkit/host.py:194-196`).
- **Stash for disabled items.** `disable` moves a definition out of host config. `enable` moves it back. Listing reads the stash, so a disabled item stays visible (`dummyindex/context/domains/toolkit/listing.py:18-42`).
- **Idempotent mutation.** Each branch returns `changed`. A repeat of `add`, `enable`, or `disable` writes nothing (`dummyindex/context/domains/toolkit/mutate.py:187-193`).
- **Preview, then apply by hash.** Apply rebuilds the preview and compares the SHA-256 of its canonical JSON (`dummyindex/context/domains/toolkit/install.py:66-70`, `dummyindex/context/domains/toolkit/install.py:396-401`).
- **Runner seam.** `gh` and `claude` calls go through one callable. Tests inject `FakeGh` and never touch the network (`dummyindex/context/domains/toolkit/facade.py:190`, `tests/context/domains/toolkit/helpers.py:34-80`).
- **Manifest as truth.** Generated bundle files are rebuilt from `toolkit.json` on each save (`dummyindex/context/domains/toolkit/bundle.py:127-130`).

## Dependencies

Upstream, `dummyindex/context/domains/toolkit/install.py` reuses the equip plugin code: `sources`, `marketplace`, `discover`, `install_plan`, and `blast_radius` (`dummyindex/context/domains/toolkit/install.py:25-37`). `dummyindex/context/domains/toolkit/host.py` calls `ensure_context_gitignore` from the build layer (`dummyindex/context/domains/toolkit/host.py:28`). Atomic writes and link checks come from `dummyindex/context/shared/atomic_io.py` (`dummyindex/context/domains/toolkit/bundle.py:23`, `dummyindex/context/domains/toolkit/paths.py:13`). At run time, install needs the `gh` and `claude` binaries.

Downstream, only the CLI and the dispatcher call the facade. No equip module imports it, so no cycle exists. The managed `.gitignore` list in `dummyindex/context/build/upgrade.py:32-34` carries the `/toolkit/` rule and the legacy cleanup (`dummyindex/context/build/upgrade.py:121-125`).

## Data model

- `ToolkitItem`: `kind`, `name`, `scope`, `enabled`, `mechanism`, `terminal_id`, `requested_scope`, and `extra_warnings` (`dummyindex/context/domains/toolkit/items.py:27-36`).
- `Layout`: frozen paths for one host scope: MCP file, settings file, skills dir, stash file, and backup mode (`dummyindex/context/domains/toolkit/host.py:34-45`).
- `Request`: 14 fields for one mutation, including both layouts and the opt-in flag (`dummyindex/context/domains/toolkit/mutate.py:66-81`).
- `Plan`: the preview dict, the resolved SHA, the fetched content, and the commands (`dummyindex/context/domains/toolkit/install.py:54-63`).
- Bundle manifest: `{"schema_version": 1, "items": [{"kind", "name", "enabled", "mechanism", "definition"}]}` (`dummyindex/context/domains/toolkit/bundle.py:48-49`, `dummyindex/context/domains/toolkit/mutate.py:412-420`).
- Stash: `{"schema_version": 1, "items": [{"kind", "name", "definition"}]}` (`dummyindex/context/domains/toolkit/host.py:208-213`).
- Preview keys: `kind`, `name`, `source`, `resolved`, `commands`, `blast_radius`, `trust`, `warnings`, and `plan_hash` (`dummyindex/context/domains/toolkit/install.py:290-311`).
- File names: `disabled.json`, `toolkit.json`, `mcp.json`, `settings.json`, `skills-dir`, and `plugins` (`dummyindex/context/domains/toolkit/constants.py:59-66`).

## Key decisions

- **Terminal scope only for proven pairs.** The spikes proved five launch mechanisms. Other pairs fail rather than guess (`dummyindex/context/domains/toolkit/constants.py:34-39`).
- **Host items fall back to project with an opt-in.** A terminal toggle for a host item is not proven. The user must pass `--allow-project-fallback`. User scope never serves as a fallback (`dummyindex/context/domains/toolkit/mutate.py:480-495`).
- **An install never enables.** Skills and MCP servers go to the stash. A plugin is installed and then disabled. The user enables an item with a separate call (`dummyindex/context/domains/toolkit/install.py:1-8`).
- **GitHub is the only source.** The source is pinned to a commit SHA. Local paths, URLs, and shell strings are refused (`dummyindex/context/domains/toolkit/constants.py:41-46`).
- **Host file first, stash second.** A crash between the two writes can lose a stash entry. It never leaves a server in neither place after an enable (`dummyindex/context/domains/toolkit/mutate.py:166-171`).
- **Only single-file skills can be disabled.** The stash holds the `SKILL.md` text and nothing else, so extra files would be lost (`dummyindex/context/domains/toolkit/mutate.py:263-269`).
- **Bundles live outside `.context/`.** They are app data. `check_out_dir` refuses a path inside `.context/` (`dummyindex/context/domains/toolkit/paths.py:131-142`).
- **Plugins install at user scope only.** The facade runs only `claude plugin install --scope user` (`dummyindex/context/domains/toolkit/install.py:233-237`).
- **Exit 2 for a bad request, exit 1 for a failed operation.** `USAGE_CODES` is the closed list (`dummyindex/context/domains/toolkit/constants.py:70-82`).

## Open questions

- Whether host writes should take a lock. See `concerns.md`.
- Whether the stash needs its own backup. See `concerns.md`.
- Whether the sibling dummyPlane schemas should be vendored into this repo, so the contract tests always run.
