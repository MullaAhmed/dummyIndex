# CLI command dispatch — spec

`confidence: INFERRED`

## Intent

The CLI dispatch layer turns command-line arguments into one bounded operation.
It keeps help and compatibility aliases consistent across entry points.
It owns the order of validation, mutation, reporting, and exit codes.
One-run safety gates cannot be bypassed by accident.

## User-visible behavior

The entry point keeps native stream encodings and escapes unrepresentable characters. Unicode help therefore works in Windows code-page terminals (`dummyindex/__main__.py:271-276`, `tests/context/cli/test_cli_output_encoding.py:28-34`).

`dummyindex ingest` aliases `dummyindex context init`. Both accept `--no-default-plugins` as the canonical one-run opt-out. `--no-superpowers` is its compatibility alias (`dummyindex/__main__.py:328-331`, `dummyindex/context/cli/help.py:18-32`). Either spelling resolves to one boolean, removed before path and flag parsing. It never persists to config (`dummyindex/context/cli/init.py:92-107`).

The gate returns before default-specific config migration, trust disclosure, Claude settings writes, runner probes, or backfill. Project indexing and selected-host guidance still run, because the flag only suppresses default plugins (`dummyindex/context/cli/init.py:26-27`, `dummyindex/context/cli/init.py:186-226`).

Claude and `both` init runs print the pinned third-party trust disclosure before any plugin config read or reconciliation. Init then migrates config, folds equipment intent, and backfills missing reviewed defaults when enabled. It reads the resulting selected `wired` set. That same set drives declaration and one materialization pass. Unrelated targets are not installed (`dummyindex/context/cli/init.py:46-84`).

Codex-only init skips the plugin step, so it never invokes the Claude default runner (`dummyindex/context/cli/init.py:228-233`). Every init then runs one best-effort upgrade (`finish_full_build`). It brings `.context/` to the installed CLI and prints one result line (`dummyindex/context/cli/init.py:235-238`, `dummyindex/context/installer/install/project_init.py:181-216`). Tests cover the Codex-to-both transition and each host upgrade call (`tests/context/cli/test_init_cli.py:220-256`, `tests/context/cli/test_init_cli.py:694-715`).

Default-plugin reporting is best-effort. Success output goes to stdout. Malformed config and per-target failures go to stderr. Neither fails a completed index build (`dummyindex/context/cli/init.py:79-84`, `dummyindex/context/cli/init.py:238`).

Config is validated before tolerant migration. Default mutation therefore fails closed instead of falling back to the built-in set (`dummyindex/context/cli/init.py:52-68`, `tests/context/cli/test_init_cli.py:385-407`). A durable `default_plugins_enabled=false` config stays byte-identical, with no settings or runner calls (`tests/context/cli/test_init_cli.py:354-381`, `tests/context/cli/test_init_cli.py:411-434`).

`dummyindex context wire` is the interactive escalation surface for declared entries. It classifies each entry read-only. A skill is satisfied when its `SKILL.md` exists on disk. A plugin is satisfied when project settings already decide it (`dummyindex/context/cli/wire.py:80-82`, `dummyindex/context/cli/requirements.py:71-92`). It prompts only for valid absent plugins. Skill and bad-target entries are surfaced as manual. Without `--yes`, non-TTY input prints a would-prompt list and never blocks (`dummyindex/context/cli/wire.py:87-100`).

An affirmative answer routes one selected entry through declaration and target-filtered materialization. A custom plugin cannot pull reviewed defaults. A reviewed default materializes only itself (`dummyindex/context/cli/wire.py:186-206`, `tests/context/cli/test_wire.py:189-271`). A per-entry failure prints `could not wire ... (left needs-user)`. The command still returns 0 after its summary (`dummyindex/context/cli/wire.py:121-138`). An absent `.context/` is exit 2. An absent config is a graceful exit 0 (`dummyindex/context/cli/wire.py:36-42`, `dummyindex/context/cli/wire.py:73-78`).

`scan-check` (`ContextSubcommand.SCAN_CHECK` → `scan.run`, `dummyindex/context/cli/__init__.py:117`) is the validation half of the codebase-scan authoring loop. It is wire-only. It calls the pure domain validator and prints. It reports all violations in one pass.

Violations carry a severity (`ScanViolationSeverity`, `dummyindex/context/enums.py:86-98`). An `error` breaks the contract. A `warning` means a check could not run. Example: a `symbolRef` has no extraction artifact on disk. The handler feeds `load_symbol_ref_index(features_dir)` into `validate_scan` (`dummyindex/context/cli/scan.py:61-63`).

Each error prints as `<json.path>: <message> [<code>]`. Warnings get a `warning:` prefix. `--json` emits `{ok, path, confidence, violations[]}`. Each violation carries `severity`. `ok` reflects errors only (`dummyindex/context/cli/scan.py:64-88`). Exit `0` means clean or warnings only, noting an uncurated seed. Exit `1` means error-severity violations. Exit `2` means no scan to check.

`context check --budget`, `--style`, and `--refs` return before drift detection (`dummyindex/context/cli/check.py:77-92`). `--budget` compares word counts against two ratchets: `.context/doc-budget.txt` and `tests/data/skill-budget.txt` (`dummyindex/context/domains/docbudget/constants.py:25-26`). Growth or a new over-ceiling doc exits `1`. A malformed ratchet exits `2` (`dummyindex/context/cli/check.py:289-293`, `dummyindex/context/cli/check.py:319-326`).

`--style` counts strict violations against `.context/style-budget.txt` (`dummyindex/context/domains/docbudget/constants.py:30`). Strict rules are sentences over 20 words and filler words. Advice rules print as `advice:` lines and never count (`dummyindex/context/cli/check.py:220-233`, `dummyindex/context/cli/check.py:327-329`). Unrecorded files allow zero violations. With no style ratchet, `--style` prints violations and a seed hint, then exits `0` (`dummyindex/context/cli/check.py:273-281`).

A style ratchet older than the current ruleset prints a re-seed hint. `--style --update-ratchet` re-seeds it (`dummyindex/context/cli/check.py:268-297`). `--update-ratchet` requires `--budget` or `--style`. Run alone, it exits `2` (`dummyindex/context/cli/check.py:72-74`). Updates only lower entries. Growth is refused with exit `1` (`dummyindex/context/cli/check.py:298-317`). `--refs` lists durable docs citing `proposals/` or `audits/` paths and exits `1` on any hit (`dummyindex/context/cli/check.py:335-345`).

Plain `check` also fails on a structurally broken `features/INDEX.json`. A duplicate or absent `feature_id`, a folder and entry out of step, or a missing or unreadable index returns `1`. Stale counts do not fail. The fix is `refresh-indexes`. The exit code is the larger of the drift code and the index code (`dummyindex/context/cli/check.py:103`, `dummyindex/context/cli/check.py:133`, `dummyindex/context/cli/check.py:167-194`, `tests/context/cli/test_check_index.py`).

`graph` registers as one handler row (`dummyindex/context/cli/__init__.py:119`). Its verbs belong to the graph-query feature.

The seam grew with the maintenance, fleet, restyle, requirements, upgrade, and features-list verbs. Each has one enum member (`dummyindex/context/enums.py:116`, `dummyindex/context/enums.py:149-152`, `dummyindex/context/enums.py:159`, `dummyindex/context/enums.py:161`). Each has one `_HANDLERS` row (`dummyindex/context/cli/__init__.py:102`, `dummyindex/context/cli/__init__.py:135-147`). Each has one help block (`dummyindex/context/cli/help.py:126`, `dummyindex/context/cli/help.py:525`, `dummyindex/context/cli/help.py:535`, `dummyindex/context/cli/help.py:602`, `dummyindex/context/cli/help.py:632`, `dummyindex/context/cli/help.py:655`, `dummyindex/context/cli/help.py:727`).

`requirements` also has a closed verb enum, `RequirementsVerb` (`dummyindex/context/enums.py:164-170`). The guard `test_every_enum_member_has_a_handler` keeps the table total (`tests/context/cli/test_debt_statusline_dispatch.py:27`).

`features-list --json` reads `features/INDEX.json` and prints it as one document. `--json` is required. Failures print an error envelope on stdout and exit `1`. Usage errors exit `2` (`dummyindex/context/cli/features.py:559-601`, `dummyindex/context/cli/help.py:126-132`). The mutating feature verbs exit `1` when another writer holds the `.context` write lock (`dummyindex/context/cli/features.py:35-39`, `dummyindex/context/cli/features.py:111-114`, `dummyindex/context/cli/features.py:314-315,546-547`). `refresh-indexes` does the same (`dummyindex/context/cli/refresh.py:35-42`).

`EVOLVE` (`dummyindex/context/enums.py:160`) is a tombstone. Its `_HANDLERS` row points at `_evolve_removed` (`dummyindex/context/cli/__init__.py:87-90`, `dummyindex/context/cli/__init__.py:146`). With any argument it prints `evolve: removed; nothing to do` and returns 0. `evolve --help` says the verb is removed (`dummyindex/context/cli/help.py:698`). The next release removes the member, handler, and block (`tests/context/cli/test_evolve_tombstone.py:14-37`).

`reconcile-stamp --feature ID` verifies one feature and records its basis. It refuses to combine with `--force`, `--to`, or `--heal-orphaned` and exits 2 (`dummyindex/context/cli/reconcile.py:94-106`, `dummyindex/context/cli/reconcile.py:118-119`). An unknown feature or unreadable record exits 2. A feature that awaits enrichment, or whose docs did not change, exits 1 (`dummyindex/context/cli/reconcile.py:233-300`).

A bare `reconcile-stamp` refuses while any feature is drifted, any file is unassigned, any feature awaits enrichment, or any record is unreadable (`dummyindex/context/cli/reconcile.py:343-405`). A held write lock or a failed write exits 1. An orphaned anchor refuses by default. `--heal-orphaned` re-baselines at HEAD with a loud warning (`dummyindex/context/cli/reconcile.py:87-92`, `dummyindex/context/cli/reconcile.py:123-150`, `dummyindex/context/cli/reconcile.py:172-177`).

`memory session-start` prints only the memory block. A SessionStart hook never fails the session (`dummyindex/context/cli/memory.py:145-149`).

Help is a read-only contract. Top-level help lists the canonical flag before the alias and labels it (`dummyindex/__main__.py:90-96`, `dummyindex/__main__.py:136-141`). `usage_for` extracts the exact subcommand block, falling back to full usage only defensively (`dummyindex/context/cli/help.py:828-848`). The `check` usage lists `--budget`, `--style`, `--refs`, and `--update-ratchet` (`dummyindex/context/cli/help.py:56-72`). Tests require `-h` and `--help` to return 0 without mutating the filesystem, for every context subcommand (`tests/context/cli/test_subcommand_help.py:26-49`).

`context hooks status` reports all five managed Claude events. It exits successfully only when all five are present (`dummyindex/context/cli/hooks.py:93-102`).

### Rebuild output and legacy root CLAUDE.md folding

Every successful `dummyindex context rebuild` exit folds a dangling legacy root `CLAUDE.md` into `.claude/CLAUDE.md`. Exits include `--changed` rebuilt, enriched-preserved, no-change skipped, bare, and full. The shared `_fold_legacy_claude_md` helper calls `migrate_claude_md_location` (`dummyindex/context/cli/rebuild.py:21-36`). The `has_foldable_legacy_claude_md` guard means rebuild never creates guidance or touches an active Codex instruction candidate. Failures warn on stderr. The exit code stays unchanged (`tests/context/cli/test_rebuild_migration.py`).

Rebuild also prints layout-migration lines, template rewrite notes, and a stamp-held notice that points to `dummyindex context upgrade` (`dummyindex/context/cli/rebuild.py:144-166`).

### Rule-copy canary (`tests/context/cli/test_cli_doc_sync_policy_canary.py`)

A second doc-sync guard sits beside `test_cli_doc_sync.py`. It reuses that module's `_DEFAULT_PLUGIN_DOCS` and `_DOC_IDS`. The existing guard asserts token presence. This one asserts that three docs restating `ALWAYS_ON_OUTPUT_POLICY` keep each rule's statement: `docs/COMMANDS.md`, `docs/guide/07-cli.md`, and `dummyindex/skills/skill.md`.

This is not byte equality, because prose differs per doc. Rows cover "at most 5 items per group", Chinese subagent prompts, and English caveman style (`tests/context/cli/test_cli_doc_sync_policy_canary.py:133-304`).

Two marker-delimited regions bound the scan: `test-anchor:policy-restatement` and `test-anchor:policy-selfapply`, which wraps the `i-have-adhd` bullet. `render_skill` strips them. Scope: it catches a dropped rule statement and a named set of inversions. It does not catch free-prose contradiction.

## Contracts

- `init.run(args: list[str]) -> int` parses the shared plugin opt-out, host, root, depth, docs, and force flags. It builds the index and writes host guidance. It installs Claude hooks when applicable. Then it runs the default-plugin boundary for Claude-enabled hosts and the upgrade step (`dummyindex/context/cli/init.py:87-238`). Usage and validation failures return `2`. A completed build stays `0` on recoverable guidance, hook, or plugin failures.
- `_wire_default_plugins_step(project_root: Path, *, platform: str, no_default_plugins: bool) -> None` owns the default action order. The order is one-run gate, disclosure, strict validation, migration and reconciliation, selected-set declaration, materialization, then rendering (`dummyindex/context/cli/init.py:17-84`).
- `_wire(out_root: Path, context_dir: Path, *, auto_yes: bool, prompt: Callable[[str], str]) -> int` classifies the ledger, prompts or reports, then prints a count summary (`dummyindex/context/cli/wire.py:47-138`).
- `_wire_plugin(out_root: Path, entry: WiredEntry) -> bool` passes the same one-entry tuple to declaration and materialization. Declaration errors, needs-user results, or install errors return `False` (`dummyindex/context/cli/wire.py:186-206`).
- `dispatch(argv: list[str]) -> int` prints usage for empty input, rejects unknown verbs with exit 2, and short-circuits any help token before the handler runs (`dummyindex/context/cli/__init__.py:151-167`).
- `usage_for(sub: ContextSubcommand) -> str` returns every canonical help block whose opening line begins with the exact subcommand token, including nested verb lines (`dummyindex/context/cli/help.py:828-848`).

## Examples

`dummyindex context init . --platform both --no-hooks` builds `.context/` and both guidance surfaces. It prints two pinned disclosures. It reconciles config, declares selected targets, probes Claude once, and attempts each target once. Coverage asserts the disclosure precedes every runner call (`tests/context/cli/test_init_cli.py:157-216`).

`dummyindex ingest . --no-default-plugins` dispatches to context `init`, builds the index, and skips every default-specific action. `--no-superpowers` takes the same path. Both leave config and settings byte-for-byte unchanged (`tests/context/cli/test_init_cli.py:354-381`).

`dummyindex context wire --root REPO --yes` over a config holding only `caveman@caveman` declares its pinned marketplace and enables it. It invokes only that target's runner sequence. (`tests/context/cli/test_wire.py:219-271`).
