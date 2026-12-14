# GUI toolkit facade — spec

`confidence: INFERRED`

## Intent

The dummyPlane GUI runs `dummyindex toolkit <verb>` to list, add, remove, enable, disable, and install MCP servers, skills, and plugins. Each call prints one JSON document on stdout. A failure prints an error envelope instead. The CLI only parses arguments and prints (`dummyindex/context/cli/toolkit.py:1-18`).

The facade works at three scopes: `terminal`, `project`, and `user`. A terminal scope changes only a per-terminal bundle that the GUI owns. A host scope changes Claude Code config files by merge, after a backup. An install never enables what it fetches. The code never starts an agent.

## User-visible behavior

### Verbs

Every verb accepts `--root DIR` and `--json`. The flag `--json` is accepted, and the output is always JSON (`dummyindex/context/cli/toolkit.py:50-58`). Without `--root`, the root is the nearest ancestor of the working directory with `.context` or `.git` (`dummyindex/context/domains/toolkit/facade.py:25-33`).

| Verb | Effect |
|---|---|
| `list` | Read-only. Prints `{"items": [...]}`. Filters: `--kind`, `--scope`. |
| `show NAME` | Read-only. Prints one item, its `launch_args`, and its `bundle_dir`. |
| `add NAME --kind K` | Adds one item. The source is `--config`, `--file`, or `--dir`, by kind. |
| `remove`, `enable`, `disable NAME` | Change one item. `--kind` is needed when a name matches two kinds. A plugin key with `@` always needs `--kind plugin`. |
| `install` | Two-step install from GitHub. See the install section. |

`show` fails with `not_found` for no match and `ambiguous_item` when a name lives in several scopes (`dummyindex/context/domains/toolkit/facade.py:102-109`). A terminal call needs `--terminal ID` and an absolute `--out-dir` outside `.context/` (`dummyindex/context/domains/toolkit/facade.py:43-53`, `dummyindex/context/domains/toolkit/paths.py:131-142`).

### Scopes and files

| Scope | MCP servers | Skills | Plugin toggles |
|---|---|---|---|
| `project` | `.mcp.json` | `.claude/skills/<name>/SKILL.md` | `.claude/settings.json` |
| `user` | `~/.claude.json` | `<claude dir>/skills/<name>/SKILL.md` | `<claude dir>/settings.json` |
| `terminal` | `<out-dir>/<id>/mcp.json` | `<out-dir>/<id>/skills-dir/` | `<out-dir>/<id>/settings.json` |

`CLAUDE_CONFIG_DIR` moves the user claude dir and the MCP file into that folder (`dummyindex/context/domains/toolkit/host.py:93-113`). A mutation without `--scope` uses `project`. A list without `--scope` shows project, user, and the terminal bundle when one is named (`dummyindex/context/domains/toolkit/facade.py:143`, `dummyindex/context/domains/toolkit/listing.py:97-106`).

### Item shape

An item has `kind`, `name`, `scope`, `terminal_id`, `enabled`, `scope_warning`, `warnings`, and `mechanism`. It adds `requested_scope` after a fallback (`dummyindex/context/domains/toolkit/items.py:52-65`). `scope_warning` is true for `project` and `user`. The warning text says that other sessions or all projects are affected (`dummyindex/context/domains/toolkit/items.py:17-20`). A disabled MCP server or skill still appears with `enabled: false`, read back from the stash (`dummyindex/context/domains/toolkit/listing.py:18-42`).

### Terminal scope and fallback

A terminal item lives in a bundle. Its `mechanism` is one of `mcp_additive`, `mcp_exclusive`, `plugin_dir`, `settings`, or `add_dir`. A terminal request is valid only for a pair that the spikes proved (`dummyindex/context/domains/toolkit/constants.py:34-39`). A pair outside the table fails with `invalid_argument`.

A terminal request for an item that lives only in host config is not proven. Without `--allow-project-fallback`, it fails with `scope_not_proven` and changes nothing. With the flag, it applies at project scope and marks the item with `requested_scope: "terminal"`. The fallback never reaches user scope (`dummyindex/context/domains/toolkit/mutate.py:480-495`). `list --scope terminal` shows host items with the same fallback fields (`dummyindex/context/domains/toolkit/items.py:68-85`).

### Mutations

A mutation prints `action`, `changed`, `item`, `launch_args`, `restart_required`, and `backup_path` (`dummyindex/context/domains/toolkit/mutate.py:565-572`). A repeat of `add`, `enable`, or `disable` returns `changed: false`. A repeat of `remove` fails with `not_found`. `restart_required` equals `changed`.

- **MCP.** `add` needs `--config`: a bare server object or `{"mcpServers": {NAME: ...}}`. The server needs a string `command` or `url` (`dummyindex/context/domains/toolkit/mutate.py:129-149`). An existing name with another definition fails with `already_exists`. `disable` moves the definition to the stash, and `enable` moves it back. `remove` drops it from both places (`dummyindex/context/domains/toolkit/mutate.py:165-224`).
- **Skill.** `add` needs `--file` with the `SKILL.md` text. `disable` works only for a single-file skill, else `skill_has_extra_files` (`dummyindex/context/domains/toolkit/mutate.py:256-269`). `remove` copies `SKILL.md` into `<toolkit dir>/backups/skills/<name>/` before it deletes (`dummyindex/context/domains/toolkit/mutate.py:285-295`).
- **Plugin.** The name is `<plugin>@<marketplace>`. A toggle sets `enabledPlugins[key]` to `true` or `false`, and `remove` deletes the key. A plugin folder has no `@`. It is valid only at terminal scope and needs `--dir` with `.claude-plugin/plugin.json` (`dummyindex/context/domains/toolkit/mutate.py:301-306`, `dummyindex/context/domains/toolkit/mutate.py:358-364`).

### Terminal bundle and launch args

The folder `<out-dir>/<terminal-id>/` holds `toolkit.json`, the only source of truth. Each save regenerates `mcp.json`, `settings.json`, `skills-dir/`, and `plugins/` from it (`dummyindex/context/domains/toolkit/bundle.py:88-130`).

`launch_args` is an argv array for the GUI to append to the agent launch. The order is fixed (`dummyindex/context/domains/toolkit/bundle.py:133-156`):
1. `--strict-mcp-config`, when an enabled MCP item uses `mcp_exclusive`.
2. `--mcp-config <mcp.json>`, when any MCP item is enabled.
3. `--plugin-dir <folder>`, once for each enabled plugin folder.
4. `--add-dir <skills-dir>`, when any skill is enabled.
5. `--settings <settings.json>`, when any marketplace plugin toggle exists.

### Stash, backups, and secrets

A disabled MCP server or skill leaves the host file and moves to `.context/toolkit/disabled.json` (project) or `<claude dir>/toolkit/disabled.json` (user). The stash and the backups hold full definitions, which can carry tokens. Before the stash or a project backup is written, the managed `.context/.gitignore` is updated to ignore `/toolkit/` (`dummyindex/context/domains/toolkit/host.py:120-125`).

Before the first write to a host file in one run, a copy `<name>.bak-<UTC stamp>` is made. Project copies go under `.context/toolkit/backups/`. User copies sit next to the file. `backup_path` reports the first copy (`dummyindex/context/domains/toolkit/host.py:128-158`).

### Install

`install --kind K --source github:<owner>/<repo>[/<path>][@<ref>]` runs in two steps. The path is a skill folder, an MCP `.json` file, or one plugin name. Any other scheme fails with `unsupported_source` before any network call (`dummyindex/context/domains/toolkit/source.py:38-69`).

- **`--preview`** resolves the ref to a commit SHA with `gh api`. It fetches the content at that SHA. It prints the commands, the blast radius, the trust data, and a `plan_hash`. It writes nothing (`dummyindex/context/domains/toolkit/install.py:217-333`).
- **`--yes --plan-hash H`** builds the preview again. A different hash fails with `stale_plan_hash`. A call with neither flag fails with `confirmation_required` (`dummyindex/context/domains/toolkit/facade.py:195-206`).
- **Result.** A skill or MCP server lands in the stash as disabled. A plugin runs `claude plugin marketplace add`, `install`, and `disable` at user scope. Plugins have no project scope (`dummyindex/context/domains/toolkit/install.py:233-237`, `dummyindex/context/domains/toolkit/install.py:336-414`).

The preview marks a repo as trusted when it is in `TRUSTED_REPOS`. This is data for the GUI. The apply step checks only the hash (`dummyindex/context/domains/toolkit/constants.py:50-57`).

### Errors and exit codes

A failure prints `{"error": {"code", "message"}}` on stdout. Exit `2` means a malformed request: a code in `USAGE_CODES`, or an argparse failure. Exit `1` means an operational failure. An `OSError` becomes `io_error` with exit `1` (`dummyindex/context/cli/toolkit.py:165-187`, `dummyindex/context/domains/toolkit/constants.py:70-82`). Help exits `0`.

## Contracts

- `toolkit_list(*, root, home, kind, scope, terminal_id, out_dir) -> dict` (`dummyindex/context/domains/toolkit/facade.py:56-75`).
- `toolkit_show(name, *, root, home, kind, scope, terminal_id, out_dir) -> dict` (`dummyindex/context/domains/toolkit/facade.py:78-121`).
- `toolkit_mutate(action, name, *, root, home, kind, scope, terminal_id, out_dir, config_file, source_file, source_dir, mechanism, allow_project_fallback) -> dict` (`dummyindex/context/domains/toolkit/facade.py:124-168`).
- `toolkit_install(kind, source, *, root, home, scope, preview, yes, plan_hash, runner) -> dict`. The `runner` argument is the `gh` and `claude` seam (`dummyindex/context/domains/toolkit/facade.py:171-206`).
- `ToolkitError(code, message)` carries a snake_case code (`dummyindex/context/domains/toolkit/errors.py:10-19`).
- Output documents match the dummyPlane schemas `toolkit-list.json` and `error-envelope.json`. Tests read them from a sibling repo (`tests/context/domains/toolkit/schema_check.py:29-37`).

## Examples

A terminal MCP add returns `launch_args` as separate argv elements, so the GUI needs no quoting (`tests/context/cli/test_toolkit_cli.py:66-95`):

```json
{"action": "add", "changed": true, "restart_required": true,
 "launch_args": ["--strict-mcp-config", "--mcp-config", "<out-dir>/t-1/mcp.json"]}
```

A repeat `add` returns `"changed": false`. A missing item prints `{"error": {"code": "not_found", ...}}` and exits `1` (`tests/context/cli/test_toolkit_cli.py:112-115`).
