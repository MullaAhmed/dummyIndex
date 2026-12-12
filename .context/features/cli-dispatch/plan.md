# CLI command dispatch — plan

confidence: INFERRED

## Bounded context

CLI dispatch owns token-to-command resolution, mutation-free help interception, command-specific argument parsing, human-readable output, and process exit codes. It does not own indexing, config persistence, plugin policy, settings mutation, or subprocess execution. Handlers coordinate those downstream domains and map their results to the process boundary (`dummyindex/context/cli/__init__.py:65-167`, `dummyindex/context/cli/init.py:87-238`).

Default-plugin responsibility is split across two CLI surfaces. `context init` is headless post-build orchestration for reviewed defaults. `context wire` is interactive escalation for declared entries that stay unsatisfied. Both reuse domain classifiers, declaration, and materialization. The CLI alone owns gates, prompts, ordering, and stdout and stderr policy (`dummyindex/context/cli/init.py:17-84`, `dummyindex/context/cli/wire.py:27-206`).

## Where it lives

- `dummyindex/__main__.py` owns top-level verbs and aliases. `ingest` rewrites to `context init`. `status` rewrites to `context status`. Neither alias enlarges the context dispatch alphabet (`dummyindex/__main__.py:328-338`).
- `dummyindex/context/cli/__init__.py` owns context dispatch: help interception, enum validation, and the complete handler table (`dummyindex/context/cli/__init__.py:65-167`).
- `dummyindex/context/enums.py` owns `ContextSubcommand`, the closed command alphabet (`dummyindex/context/enums.py:101-161`). That includes `MAINTAIN`, `FLEET`, `RESTYLE`, `REQUIREMENTS`, `UPGRADE`, `FEATURES_LIST`, `DRIFT_ACK`, and the `EVOLVE` tombstone. It also holds `RequirementsVerb` and the scan wire-format enums `ScanEvidence` and `ScanViolationSeverity` that `scan-check` consumes (`dummyindex/context/enums.py:71-98`, `dummyindex/context/enums.py:164-170`).
- `dummyindex/context/cli/common.py` owns cross-handler parsing primitives and the shared value-taking flag set (`dummyindex/context/cli/common.py:55-82`, `dummyindex/context/cli/common.py:112-158`).
- `dummyindex/context/cli/help.py` owns the canonical context usage template and derives exact subcommand slices from it (`dummyindex/context/cli/help.py:798-840`).
- The maintenance family follows a one-row pattern. `maintain`, `fleet`, `drift_ack`, `restyle`, `requirements`, and `upgrade` register through `_HANDLERS` rows only (`dummyindex/context/cli/__init__.py:135-147`). The `evolve` row points at `_evolve_removed` (`dummyindex/context/cli/__init__.py:87-90`, `dummyindex/context/cli/__init__.py:146`).
- `dummyindex/context/cli/init.py` owns build and init parsing. It also owns the ordered reviewed-default post-build boundary and the closing upgrade step. `dummyindex/context/cli/wire.py` owns nonblocking interactive resolution of `config.wired` (`dummyindex/context/cli/init.py:17-238`, `dummyindex/context/cli/wire.py:27-206`).
- `dummyindex/context/cli/check.py` owns `--budget`, `--style`, `--refs`, `--update-ratchet`, and the `features/INDEX.json` consistency check. Budget and style share `_run_ratchet_check` (`dummyindex/context/cli/check.py:77-92`, `dummyindex/context/cli/check.py:170-194`, `dummyindex/context/cli/check.py:236-332`).
- `dummyindex/context/cli/reconcile.py` owns the read-only report and both stamp modes: per-feature verify and the bare anchor advance (`dummyindex/context/cli/reconcile.py:31-82`, `dummyindex/context/cli/reconcile.py:83-300`).
- `dummyindex/context/cli/memory.py` prints only the SessionStart memory block (`dummyindex/context/cli/memory.py:145-149`).

## Architecture in three sentences

Top-level aliases feed a context dispatcher. It validates one enum-backed command, intercepts help, and invokes one registered function. Each handler parses its own syntax. `init` builds first, then runs reviewed defaults in fixed order: gate, disclose, validate, reconcile, declare, materialize, render. It ends with one upgrade step. `wire` keeps prompts out of headless init, classifying the ledger read-only and passing one approved entry through the same seams.

## Dispatch flow

1. `__main__.main` resolves top-level commands. `context` forwards argv unchanged. `ingest` prepends `init`. `status` prepends `status` (`dummyindex/__main__.py:325-338`).
2. `dispatch` prints full context help for empty or bare-help input. It constructs `ContextSubcommand` to reject unknown verbs. Failure returns exit 2 with canonical usage (`dummyindex/context/cli/__init__.py:151-161`).
3. `_wants_help` scans the remaining tokens with the same value-taking flag set used by path parsing. Any help token short-circuits to `usage_for` before mandatory flags, prompts, or side effects (`dummyindex/context/cli/__init__.py:65-84`, `dummyindex/context/cli/__init__.py:162-167`).
4. `_HANDLERS` maps every enum member to one `run(list[str]) -> int` function. The table is the only execution edge after validation (`dummyindex/context/cli/__init__.py:93-148`).
5. `usage_for` slices one canonical template by word-bounded top-level command tokens. So `reconcile` cannot capture `reconcile-stamp` or `reconcile-gate` (`dummyindex/context/cli/help.py:807-840`).

## Default-plugin orchestration flow

1. `init.run` removes one-run boolean gates before shared path parsing. The canonical `--no-default-plugins` and legacy `--no-superpowers` spellings collapse into one non-persisted boolean (`dummyindex/context/cli/init.py:92-107`).
2. Init validates platform and depth. It rejects a destructive rebuild of an enriched index unless `--force` is set. Then it completes the deterministic build and selected host guidance (`dummyindex/context/cli/init.py:109-214`).
3. Claude hooks install as a best-effort integration. Only Claude and `both` hosts enter the default-plugin step. Codex-only skips it and never executes Claude default-plugin orchestration (`dummyindex/context/cli/init.py:216-233`).
4. `_wire_default_plugins_step` returns on the one-run opt-out. That happens before any default-specific import, disclosure, config read or migration, settings action, or runner probe (`dummyindex/context/cli/init.py:26-27`).
5. Active runs print the third-party trust disclosure. They strictly validate config and migrate stale schema. They fold equipment plugins into `wired`, reconcile missing reviewed defaults, and reread config. Malformed config prints one warning and stops defaults (`dummyindex/context/cli/init.py:46-68`).
6. The exact selected `wired` tuple and resolved applicability feed both `wire_default_plugins` and `install_default_plugins`. Declaration completes before materialization. This prevents an unrelated all-default second pass (`dummyindex/context/cli/init.py:70-78`).
7. Pure domain renderers split informational and warning lines. The CLI sends them to stdout and stderr. Target failures do not become init failures after the index build (`dummyindex/context/cli/init.py:79-84`).
8. Every host then calls `finish_full_build`. It runs `_upgrade_step` with the refresh result of the build. The step reports failures as warnings and never changes the exit code (`dummyindex/context/cli/init.py:235-238`, `dummyindex/context/installer/install/project_init.py:181-216`).

## Source-evidenced patterns

- **Closed-alphabet handler table.** `ContextSubcommand` is both validator and key type for `_HANDLERS`. Routing cannot reach an unregistered string command (`dummyindex/context/enums.py:101-161`, `dummyindex/context/cli/__init__.py:93-148`). A new command costs one enum member, one import, one table row, and one help block. Recent additions changed no dispatcher logic.
- **Help-before-handler guard.** Central interception makes every context help path read-only, whatever the handler does (`dummyindex/context/cli/__init__.py:65-84`, `dummyindex/context/cli/__init__.py:162-167`).
- **Ordered post-build saga.** Default-plugin steps can recover independently after the build. Their order is strict, and selected state flows forward through every stage (`dummyindex/context/cli/init.py:17-84`).
- **Fail-closed validation before tolerant healing.** Strict `read_config` runs before migration and reconciliation helpers. Corrupt config cannot seed reviewed defaults (`dummyindex/context/cli/init.py:52-68`).
- **Selected-state continuity.** One `wired` tuple feeds declaration and materialization. Interactive wire narrows that invariant to a one-entry tuple (`dummyindex/context/cli/init.py:70-78`, `dummyindex/context/cli/wire.py:186-206`).
- **Dual-stream result rendering.** Domain functions render `(info, warn)`. The CLI assigns stdout or stderr. Domain code does not print (`dummyindex/context/cli/init.py:79-84`).
- **Prompt adapter with non-TTY guard.** `_PROMPT` is injectable. `--yes` bypasses it. Non-TTY input reports planned prompts without blocking (`dummyindex/context/cli/wire.py:22-24`, `dummyindex/context/cli/wire.py:90-100`).
- **Doc-as-data slicing.** One help template serves full and per-command usage. Word-bounded extraction supports verb families without prefix collisions (`dummyindex/context/cli/help.py:798-840`).
- **Shared parse alphabet.** `_FLAGS_TAKING_VALUE` drives both help scanning and path and root forwarding. The two token walkers cannot disagree about which token is a value (`dummyindex/context/cli/common.py:55-82`, `dummyindex/context/cli/common.py:112-158`).

## Dependencies and ownership

- **Upstream:** `dummyindex.__main__.main` is the process entry and owns aliases. `cli.dispatch` owns only the context namespace (`dummyindex/__main__.py:271-345`).
- **Command identity:** `ContextSubcommand` is imported by dispatcher and help. Handler registration and help blocks must stay complete for the same enum (`dummyindex/context/cli/__init__.py:13-58`, `dummyindex/context/cli/help.py:12`).
- **Init downstream:** the build runner owns deterministic output. Config owns schema, migration, and intent reconciliation. `default_plugins` owns the trust registry, settings declaration, materialization, and pure renderers. Hook and output modules own host integrations. The installer package owns the upgrade step (`dummyindex/context/cli/init.py:38-44`, `dummyindex/context/cli/init.py:186-238`).
- **Wire downstream:** config owns the persisted ledger. `cli.requirements.classify_wired` wraps the shared plugin classifier and adds an on-disk check for skills. Declaration and materialization operate on the one approved entry (`dummyindex/context/cli/wire.py:60-82`, `dummyindex/context/cli/requirements.py:71-92`, `dummyindex/context/cli/wire.py:186-206`).
- **Output contract:** handlers return integers and print only boundary text. Target failures and declines are output states, not dispatcher exceptions (`dummyindex/context/cli/init.py:79-84`, `dummyindex/context/cli/wire.py:121-138`).

## Data model

The dispatcher carries `list[str]`, `ContextSubcommand`, handler callables, and integer exit codes. It persists nothing. `_HANDLERS` is the runtime routing table. `USAGE` is the canonical human contract (`dummyindex/context/cli/__init__.py:93-148`, `dummyindex/context/cli/help.py:758`).

`init` carries one local default-plugin state tuple: `(wired, default_plugins_enabled)`. The tuple comes from reread config, or from `default_wired()` only when config is absent. The same `wired` selection feeds both domain passes (`dummyindex/context/cli/init.py:62-78`). `wire` carries classified `(WiredEntry, WiredClass)` pairs. It also carries transient `wired_now`, `skipped`, and `remaining` buckets. It never rewrites the config ledger (`dummyindex/context/cli/wire.py:80-138`).

Exit semantics are command-specific within a shared convention. Exit 0 means success or best-effort completion. Exit 2 means usage or config validation failed at the boundary. Handlers define other codes. The dispatcher forwards codes unchanged (`dummyindex/context/cli/__init__.py:151-167`).

## Key decisions

- **Help wins before all handlers.** A literal help flag used as a value is an accepted edge case. Preventing accidental mutating probes is the stronger invariant (`dummyindex/context/cli/__init__.py:65-84`, `dummyindex/context/cli/__init__.py:162-167`).
- **Enum construction is command validation.** One alphabet drives routing and help identity. No duplicate string validator can drift (`dummyindex/context/cli/__init__.py:156-161`, `dummyindex/context/enums.py:101-161`).
- **The plugin opt-out gates plugin work, not indexing.** Init still builds and writes selected host guidance before the default step. The canonical help text promises only to skip default Claude plugins (`dummyindex/context/cli/help.py:18-32`, `dummyindex/context/cli/init.py:186-233`).
- **Disclosure precedes mutation.** Third-party provenance prints before config healing, settings writes, or runner probes (`dummyindex/context/cli/init.py:46-49`).
- **Corruption is not absence.** Strict config validation stops defaults. It does not fall back to `default_wired()` on malformed state (`dummyindex/context/cli/init.py:52-68`).
- **Reconciliation is visible in the same run.** Config is reread after migration, equipment folding, and reviewed-default backfill. That exact ledger drives both downstream stages (`dummyindex/context/cli/init.py:55-78`).
- **Headless init never prompts.** Classification and effects stay non-interactive. `context wire` owns explicit confirmation and non-TTY behavior (`dummyindex/context/cli/wire.py:1-8`, `dummyindex/context/cli/wire.py:90-100`).
- **Interactive approval is target-scoped.** The one selected entry goes to both declaration and materialization. Approving a custom target cannot install unrelated reviewed defaults (`dummyindex/context/cli/wire.py:186-206`).
- **Per-target failure is reported, not escalated.** The index is already complete when defaults run. Init returns 0 after warning output (`dummyindex/context/cli/init.py:79-84`, `dummyindex/context/cli/init.py:238`).

## Open questions

- Should init return or emit a structured aggregate that separates build, guidance, hooks, declaration, and materialization outcomes? Automation must parse stdout and stderr to detect partial readiness.
- Should `context wire` recognize a reviewed built-in and render its pinned trust disclosure? It currently labels every absent valid plugin "untrusted" (`dummyindex/context/cli/wire.py:158-165`).
- Should an interactive declaration or materialization failure return nonzero, or offer JSON output? The command reports needs-user and exits 0 (`dummyindex/context/cli/wire.py:121-138`).
- Should `usage_for` and handler completeness come from one declarative command registry? Enum, handler table, and help template remain three authored structures.
- Should `_FLAGS_TAKING_VALUE` become command-aware? Its global view favors help over ambiguity. A token such as `--status` can be a value flag for one command and a boolean mode for another.
