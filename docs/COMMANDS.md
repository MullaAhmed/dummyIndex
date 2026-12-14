# Commands

This page lists every dummyindex command in one place.
Each command is available as a **slash command** in Claude Code and as an equivalent **`$skill-name` mention** in Codex.
The active agent also runs CLI commands as its deterministic backbone.
The only terminal commands a human runs are the one-time install bootstrap.

For the long-form description of each CLI command and all its flags, see
[guide/07-cli.md](guide/07-cli.md). This page is the quick reference.

---

## Agent commands

Use the Claude spelling in Claude Code and the Codex spelling in Codex. Codex
also lists them through `/skills`.

| Claude Code | Codex | What it does |
|---|---|---|
| `/dummyindex` | `$dummyindex` | **Setup mode.** Ingest the repo, run the council, and write the host guidance. Claude also installs managed hooks. |
| `/dummyindex <path>` | `$dummyindex <path>` | Scope the run to a subdirectory or absolute path. |
| `/dummyindex --refresh` | `$dummyindex --refresh` | Regenerate `.context/` indexes from disk (no council). |
| `/dummyindex --recouncil [feature]` | `$dummyindex --recouncil [feature]` | Re-run the council for the whole repo, or one feature. |
| `/dummyindex --reconfigure` | `$dummyindex --reconfigure` | Re-run onboarding. Codex-only uses `current` with no Claude hook; `both` uses `current` and retains or asks for Claude's hook preference. |
| `/dummyindex --reorg-docs` | `$dummyindex --reorg-docs` | Run the destructive in-place documentation reorg *alone* (guarded; clean tree required). The phase itself is part of the normal pipeline — this is not an enable flag. |
| `/dummyindex-plan "<feature>"` | `$dummyindex-plan "<feature>"` | Feature request → consistency-checked proposal and shared capability preparation on either host. |
| `/dummyindex-build` | `$dummyindex-build` | Drive the proposal checklist wave-by-wave; both hosts read shared mandates and can use native delegates without a manifest. |
| `/dummyindex-equip` | `$dummyindex-equip` | Prepare/evolve canonical capabilities in `.context/equipment/`; native discovery adapters are optional. |
| `/dummyindex-remember` | `$dummyindex-remember` | Save a cross-session handoff to `.context/session-memory/`. |
| `/dummyindex-audit "<description>"` | `$dummyindex-audit "<description>"` | Run an adversarial audit panel and write a ranked report. |
| `/dummyindex-gc` | `$dummyindex-gc` | Sweep stale generated proposals/audits with confirmation. |
| `/dummyindex-update` | `$dummyindex-update` | Update the CLI, selected host skills, and repo wiring non-destructively. |
| `/tokens` | `/status` or `/usage` | Host-native token information. `dummyindex usage` parses Claude transcripts, so it is intentionally not exposed as a Codex skill. |

---

## CLI commands (the agent's backbone)

**The agent runs these, not you.** They have no LLM cost.
They are the deterministic backbone that the
skill and council invoke to move bytes around atomically.

They are listed here for
transparency, not as a human workflow.
Your interface is the slash commands above.
The one exception is the **Install** bootstrap below.
A human runs it once in a
terminal to put the skill in place.

`dummyindex --help` / `dummyindex context --help` print the authoritative,
version-current list.

### Install — the human bootstrap (run once, in a terminal)

The only CLI commands a human runs by hand. Everything from the next subsection on
is agent-invoked.

| Command | What it does |
|---------|--------------|
| `dummyindex install [--platform claude\|agents\|both] [--scope user\|project] [--dir PATH] [--skill-only] [--no-onboarding] [--defaults] [--no-default-plugins] [--no-superpowers] [--dedupe user\|project] [--force-downgrade]` | Register the selected host skill family; on a git repo, also build `.context/` and write host guidance. **`--platform` defaults to `both`** — a flagless install is universal (a documented compatibility break with the previous claude-only default); pass `claude`/`agents` to narrow to one host. `agents` is the platform-agnostic selector — `.agents/skills` + a managed `AGENTS.md` block, discoverable by Codex, Cursor, Copilot CLI, OpenCode, Amp, Gemini CLI, Goose, Pi, Cline, and other Agent-Skills/AGENTS.md harnesses; `codex` is a **deprecated alias** for `agents` (still works, prints one deprecation warning, renders byte-identical skill trees). Defaults: Claude=`sonnet`/hooks on; agents=`current`/hooks off; both=`current`/Claude hooks on. `--no-default-plugins` skips all native default plugins for this run; `--no-superpowers` is its compatibility alias. Rerunning install also **repairs** stale installed copies within the invocation's selected platform(s) × targeted scope (see below); `--dedupe user\|project` removes a duplicate skill-family copy at the named scope (flag-only, no prompt; never touches commands or guidance); `--force-downgrade` lets repair rewrite a copy stamped newer than this package (report-only otherwise). |
| `dummyindex uninstall [--platform claude\|agents\|both] [--scope user\|project] [--dir PATH]` | Remove the selected host skill family and Claude command aliases when selected. **`--platform` defaults to `both`**, matching install, so a flagless uninstall removes exactly what a flagless install wrote; pass `claude`/`agents` to narrow. Project-scope `agents`/`codex` removes that project's managed block; user-scope `agents`/`codex` removes global guidance plus only a current/`--dir` project block stamped as its auto-init. Claude guidance/hooks remain intact. `codex` is a deprecated alias for `agents`. |

#### Reviewed default plugins and project policy

Claude and `both` installs declare and best-effort materialize these four
native Claude plugins in project settings:

- `superpowers@claude-plugins-official` from the official marketplace.
- `caveman@caveman` from `JuliusBrussee/caveman` (tracks the latest upstream
  default branch). Its reviewed surfaces are skills and commands plus
  `SessionStart` and `UserPromptSubmit` Node command hooks (`runs_code=true`).

  Install writes `.caveman.json` as `{"defaultMode": "manual"}`, so caveman starts inactive.
  It skips the write when `.caveman.json` or `.caveman/config.json` already exists.
  It also skips the user home directory, Codex-only installs, and `caveman@caveman` set to `false`.
  `/caveman` still works. Env var `CAVEMAN_DEFAULT_MODE` overrides the file.
<!-- test-anchor:policy-selfapply:begin -->
- `i-have-adhd@i-have-adhd` from `ayghri/i-have-adhd` (tracks the latest
  upstream default branch). Its reviewed surfaces are one skill plus an opt-in
  `SessionStart` shell command hook (`runs_code=true`).

  The hook injects the full rules only when a per-profile `.i-have-adhd-always` flag exists. The skill declares `disable-model-invocation: true`. Enabling the plugin alone therefore never makes it self-apply.

  Dummyindex's project policy and per-prompt reminder are the profile-independent carrier of the behavior. They stand alone with the plugin absent.
<!-- test-anchor:policy-selfapply:end -->
- `ponytail@ponytail` from `DietrichGebert/ponytail` (tracks the latest
  upstream default branch). Its reviewed surfaces are skills and commands. Its
  hooks are `SessionStart`, `SubagentStart`, and `UserPromptSubmit` Node
  command hooks. Also reviewed: a band UI module with local task ledger
  (`runs_code=true`).

  The webhook is empty by default. Once a user sets it,
  every task row leaves the machine. The `SubagentStart` hook injects the
  ponytail ruleset into every subagent, including dummyindex-dispatched ones.
  It applies when mode is not `off`.
  Default mode is `full`.

Third-party sources track latest because Claude Code materializes
marketplaces with `git clone --branch <ref>`. That command accepts branch or
tag names, but never a commit SHA. A commit pin can never install.

The three third-party records are a narrow reviewed built-in exception. They do
not weaken `context equip` approval for any other third-party source. Adding or
swapping a source requires a new source review and release.

<!-- test-anchor:policy-restatement:begin -->
A Codex-only run creates no `.claude/**` state and invokes no Claude runner.

Every dummyindex-managed project receives the same always-on output policy
through its managed project guidance.

Apply it on every reply without waiting for an invocation.
Replies use the `i-have-adhd` shape at minimum verbosity, not `caveman` chat voice.
Lead with the outcome or next action.
Keep prose compact.

Number multi-step work, at most 5 items per group.
Suppress tangents and restate current state.
Preserve technical and safety detail.
Subagent prompts and SendMessage bodies use concise Chinese with caveman rules.
Code, commits, docs, and final reports stay English.
Repo docs follow ASD-STE100.

Before acting, compare the request with every exposed skill's trigger rules and invoke every match without waiting to be asked.
Explicit user formatting requests and safety requirements win.
The policy is project-scoped.
It is not added to Codex's global guidance.
<!-- test-anchor:policy-restatement:end -->

Opt-outs are deliberately separate:

- **One run, all defaults:** `--no-default-plugins` skips reconciliation,
  marketplace/settings changes, and materialization of all four native
  defaults. `--no-superpowers` remains a compatibility alias with identical
  behavior. Neither flag persists an opt-out or removes the project policy.
- **Durable, all defaults:** set `default_plugins_enabled` to `false` in
  `.context/config.json`. Later installs do not backfill defaults.
- **Durable, one target:** set that target to `false` in project or local
  `enabledPlugins`.

  dummyindex preserves the tombstone and does not materialize it.

A malformed `.context/config.json` fails closed: dummyindex warns and performs
no default marketplace, enabled-plugin, runner, backfill, or config mutation.

#### Platform selector, repair-on-reinstall, and dedupe

`--platform agents` is the primary, platform-agnostic selector.
It installs the `.agents/skills` family and a managed `AGENTS.md` block.
Codex, Cursor, Copilot CLI, OpenCode, Amp, Gemini CLI, Goose, Pi, Cline, and
any other harness can discover it.
A harness qualifies when it scans the open Agent Skills and `AGENTS.md` conventions.

`--platform codex` is a **deprecated alias** for `agents`.
It still works.
It prints one `warning: --platform codex is deprecated, use --platform agents`
line to stderr.
It renders **byte-identical** skill trees to `agents`.

Rerunning `dummyindex install` (directly, or via `/dummyindex-update` /
`$dummyindex-update`) does more than restamp the version.
It **repairs** copies an older dummyindex left behind (a stale Codex-only
preamble, a stale managed `CLAUDE.md`/`AGENTS.md` block).
It scopes the repair to *this* invocation's selected platform(s) at *this*
invocation's targeted scope root.

`.claude/**` is written only when `claude` is selected.
`.agents/**` is written only when `agents`/`codex` is selected.
`--skill-only` behaves as before.

A copy is rewritten only when it carries ownership proof.
Ownership proof is a `.dummyindex_version` stamp, or the legacy
`## Codex host compatibility` heading.
Its stamp is also older than the running package version.

A stamp newer than the package, or an unparseable or `unknown` stamp, is left alone and reported.
Pass `--force-downgrade` to rewrite such a copy.
A directory-name match with no ownership proof never triggers a write.

Symlinked copies are refused and reported, never written through.
`~/.codex/skills` is never touched, because dummyindex has never written there.

Every other detected copy is report-only.
That covers a different host, a different scope, or an unproven or orphaned copy.
The report prints the exact install command that would repair it.

When one skill family exists at both user and project scope, repair
reports both paths.
It deletes neither copy implicitly.

`--dedupe user\|project` removes the named scope's skill-family copy.
It is flag-only, with no interactive
prompt, so it stays CI-safe.
It never removes slash commands or managed
guidance blocks.
It never runs the full `uninstall` orchestration.

A repo
whose user-scope and project-scope roots resolve to the same directory is
never treated as a duplicate.

**Cursor free win:** Cursor already reads `.claude/agents/` natively.
So a repo's `context equip`-generated Claude agents work in Cursor with no extra
rendering.
This is a deliberate omission from this feature's scope, not a gap.
No separate `.cursor/agents` rendering was built.

### Index / backbone

| Command | What it does |
|---------|--------------|
| `dummyindex ingest [path] [--root DIR] [--platform claude\|codex\|both] [--no-hooks] [--no-default-plugins] [--no-superpowers] [--force] [--depth light\|standard\|deep] [--docs PATH]...` | Build `.context/` plus selected host guidance. Alias for `context init`; `--force` permits replacing a curated index. The default-plugin flags use the one-run semantics above. |
| `dummyindex context init [path] [--root DIR] [--platform claude\|codex\|both] [--no-hooks] [--no-default-plugins] [--no-superpowers] [--force] [--depth light\|standard\|deep] [--docs PATH]...` | Same as `ingest`. |
| `dummyindex context rebuild [--changed] [--full] [path] [--root DIR] [--docs PATH]...` | Full or incremental (`--changed`) re-index. On an enriched index `--changed` preserves the curated taxonomy + enrichment and only refreshes deterministic artefacts (reports drift); `--full` forces a destructive re-cluster. |
| `dummyindex context bootstrap [path] [--root DIR] [--platform claude\|codex\|both]` | Regenerate the selected host guidance: Claude's managed `CLAUDE.md` block, the active Codex project instruction file, or both (default: Claude). |
| `dummyindex status [path] [--root DIR] [--json]` | Read-only overview (also `dummyindex context status`): index present + enriched?, `.context` stamp vs CLI version, commit-anchored drift one-liner, equipment item count + schema version, proposal done/total, session-memory presence. Never initialized → exit 0, writes nothing. |
| `dummyindex context statusline [path] [--root DIR]` | Print the cached `.context/` freshness badge (`[ctx ✓]` / `[ctx: E edited · A anchored]`) for a shell `statusLine`. Reads the pre-computed badge cache (written by the SessionStart `plan-update` path); never recomputes. Missing/malformed cache or any error → empty stdout, exit 0. |
| `dummyindex context drift-ack [path] [--root DIR] (--feature ID [--path REL] [--reason TEXT] \| --list \| --clear)` | Acknowledge drift rows as false positives: append-only entries in committed `.context/drift-acks.json`, suppressed only while the file's bytes match `acked_sha` (any edit auto-expires). `--list` prints acks; `--clear` drops them. Off-git repos use content sha256. |
| `dummyindex context check [path] [--root DIR] [--auto-refresh] [--quiet] [--docs PATH]... [--versions]` | Manifest-based drift check (manual). `--versions` separately compares CLI/context with every repo/user × Claude/Codex skill stamp, reports PATH shadowing, and always exits 0. |
| `dummyindex context plan-update [path] [--root DIR] [--json]` | Drift report for the SessionStart hook (advisory; markdown to stdout). `--json` swaps it for a stable envelope: `{edited, anchored: {unassigned_new_files, awaiting_enrichment, drifted_features}, suppressed, acked}`. |
| `dummyindex context reconcile-gate [path] [--root DIR]` | Stop-hook gate (reads hook JSON on stdin). Emits a `decision: block` that blocks session exit **once** when `.context/` is stale after a substantial session, directing the agent to run the scoped council/reconcile + `reconcile-stamp`. Drift-only, scoped, block-once (`stop_hook_active`); silent when fresh / trivial / opted out. **The hook never writes or stamps `.context/`** — the agent does. |

**`check` ratchets and reference checks:**

- `--budget` enforces word-count ratchets in `.context/doc-budget.txt` and `tests/data/skill-budget.txt`.
- `--style` enforces the style ratchet in `.context/style-budget.txt`. It flags sentences over 20 words and filler words.
- With no style ratchet, `--style` only reports and prints the seed command. It exits 0.
- `--refs` lists durable docs that cite `proposals/` or `audits/`. A hit exits 1.
- `--update-ratchet` needs `--budget` or `--style`. It updates only the named group and only lowers entries. Alone, it exits 2.
- Word or violation growth, or an unrecorded overage, exits 1.

### Hooks

| Command | What it does |
|---------|--------------|
| `dummyindex context hooks install\|uninstall\|status [path] [--root DIR] [--global]` | Manage the managed Claude Code hooks in `.claude/settings.json`: UserPromptSubmit static output/skill contract **plus bounded skill-correction feedback**, SessionStart drift/memory/GC signal **plus one silent feedback refresh**, Stop handoff nudge **+ reconcile gate**, PreCompact breadcrumb, and PreToolUse `Write` doc guard. `--global` targets `~/.claude/settings.json` so they fire in every repo; a repo's own `--local` install overrides the global one. |
| `dummyindex context hooks defer-check [path] [--root DIR]` | Exit-code probe used by the global hook guard: exit 0 (defer) when the repo has its own `--local` dummyindex hooks, else exit 1. Prints nothing. |

**PreToolUse language hint:** the PreToolUse matcher is `Write|Edit|MultiEdit|Agent|Task|SendMessage`. For `Agent` and `Task`, the hook reads `prompt`. For `SendMessage`, it reads `message`. Code, URLs, and paths are removed first. Text under 200 characters is then not judged.

It warns when the CJK share (CJK characters / (CJK characters + Latin words)) is below 0.5, via `additionalContext`. It never denies, and `doc_guard_enabled` does not turn it off.

**Reconcile-gate opt-out:** set `"auto_council": false` in `.context/config.json` to disable the gate for a repo.

This works even when the global hooks are installed. It is an opt-out, not an opt-in. An absent file or key means enabled.

### Retrieval

| Command | What it does |
|---------|--------------|
| `dummyindex context query "..." [--root DIR] [--top-k N] [--budget N] [--json]` | Ranked feature shortlist for a question (PageIndex-style, no LLM). |
| `dummyindex context debt [path] [--root DIR] [--write] [--json]` | Technical-debt ledger over the repo's Python source: a per-file, path-sorted list of `TODO`/`FIXME`/`HACK`/`DEBT` markers, each tagged with its upgrade trigger. `--write` persists `.context/debt.md`; `--json` for machine output. Deterministic, no LLM. |

### Onboarding & config

| Command | What it does |
|---------|--------------|
| `dummyindex context preflight [path] [--root DIR] [--json]` | Read-only inventory of the repo's `.claude/` setup; actionable on Claude and informational during a Codex-only run. |
| `dummyindex context onboard [path] --model ... [--scope ...] [--mode ...] [--hook\|--no-hook] [--doc PATH]... [--platform claude\|codex\|both] [--defaults]` | Persist first-run council preferences. `--defaults` uses the explicit platform or infers managed guidance (Claude fallback when absent). Codex-only persists `current`/hooks off; Claude-only uses `sonnet`/hooks on; `both` uses `current`/Claude hooks on. The host workflow then runs `hooks install` or `hooks uninstall` so Claude's live managed-hook state matches that preference. |
| `dummyindex context config show [path] [--root DIR]` | Print `.context/config.json` (exit 1 if none yet). |

### Usage (token reporting)

A human checks tokens via the **`/tokens`** slash command (above), which wraps
`dummyindex usage`. The agent calls these directly.

| Command | What it does |
|---------|--------------|
| `dummyindex usage` | Current chat: context window now + deduplicated session totals incl. subagents. This is what `/tokens` runs. |
| `dummyindex usage chat` | Same as `dummyindex usage` (the default). |
| `dummyindex usage daily` | Per-day token totals aggregated across every project. |
| `dummyindex usage session` | Per-session token totals across every project. |
| `dummyindex usage monthly` | Per-month token totals across every project. |
| `dummyindex usage blocks` | Usage grouped into billing blocks across every project. |

### Session memory

| Command | What it does |
|---------|--------------|
| `dummyindex context memory session-start\|roll\|init [path] [--root DIR]` | Cross-session memory store under `.context/session-memory/`. |
| `dummyindex context memory nudge [--root DIR]` | Claude Stop-hook command: prints a handoff CTA (`additionalContext`) for significant, un-saved sessions. Auto-installed on Claude only. |
| `dummyindex context memory breadcrumb [--root DIR]` | Claude PreCompact-hook command: writes a deterministic breadcrumb to `now.md`. Auto-installed on Claude only. |
| `dummyindex context memory mine [--root DIR]` | Claude SessionStart command: scan only root main-thread transcripts for this exact repo across the active, standard, and `.claude-*` profiles; refresh `.context/cache/skill-feedback.json` silently and fail-open. |
| `dummyindex context memory prompt-context [--root DIR]` | Claude UserPromptSubmit command: combine validated cached feedback with explicit corrections/revocations in the current prompt and emit one bounded hook JSON payload, or nothing. |

The skill-feedback branch is derived from Headroom's deterministic transcript
mining technique. It has a narrower privacy boundary. Only external human
prompt rows with an exact row-level `cwd` are considered. Nested subagents and
tool inputs/results are never opened by this path.

The schema-1 cache holds at most 64 safe skill slugs and counts. It holds no
prompt, excerpt, UUID, timestamp, path, or profile name.

Runtime reads reject symlinks, malformed or oversized files, and unknown fields.
Prompt context is fixed product text. It is capped at eight skills and 1,600
characters. Two positive events after the latest revocation make feedback durable.

The older `failure-patterns.md` tool-signature miner remains an explicit command
path and is not wired into hooks.

### Build loop

The `context equip ...` CLI family below prepares shared capabilities used by
both hosts. Claude-specific discovery and hooks are optional native adapters.
A missing manifest does not block either host's native delegation.

| Command | What it does |
|---------|--------------|
| `dummyindex context propose --slug S --title "..." [--root DIR] [--force]` | Scaffold + consistency-scan a proposal (`spec.md`/`plan.md`/`checklist.md`). |
| `dummyindex context equip [apply\|add-specialist\|status\|refresh\|reset\|uninstall\|patch] [...]` | Prepare and evolve canonical capability bodies in `.context/equipment/`. `apply --platform claude` adds thin native references and supported hooks; default preparation creates no new Claude setup, while existing pristine bodies migrate to references. |
| `dummyindex context equip discover [QUERY] [--repo OWNER/NAME] [--json]` | Plugin manager: search the marketplaces + GitHub and print a ranked **dry-run** plan with each candidate's blast radius (auto-matches detected capabilities when no QUERY). |
| `dummyindex context equip install <plugin>@<marketplace> [--yes] [--scope project\|local\|user] [--repo OWNER/NAME] [--usage-doc PATH\|--skip-usage-doc]` | Wire an approved plugin natively into `.claude/settings.json` (`extraKnownMarketplaces` + `enabledPlugins`), **or vendor a collection skill** into `.claude/skills/`; records it in `equipment.json`. `--yes` required to enable an untrusted, code-running plugin. **Exactly one** of `--usage-doc PATH` / `--skip-usage-doc` is mandatory (else exit 2) — the usage playbook. |
| `dummyindex context equip verify <plugin>@<marketplace> [--root DIR]` | Read-only supply-chain drift check: re-resolve an installed plugin against upstream and report whether its pinned sha still matches. |
| `dummyindex context equip remove NAME [--root DIR] [--delete-file] [--keep-wiring]` | Drop one item from the manifest (and its `settings.json` wiring); `--delete-file` also removes a PRISTINE generated/vendored file. |
| `dummyindex context build --proposal S (--next-wave \| --next \| --check "<item>" \| --skip "<item>" --reason "<why>" \| --status) [--check-timeout S] [--json]` | Deterministic state machine over a proposal's checklist; `--check` runs the item's declared check command before it ticks; `--next-wave` emits the whole parallel-dispatch frontier (`## Wave N` group); `--skip` closes an item as `- [~]` with a mandatory `--reason`. |

### Enrichment, features & council (called by the skill/council)

The council calls these to move bytes around atomically. A human never runs them by hand.

| Command | What it does |
|---------|--------------|
| `dummyindex context enrich-plan` / `enrich-apply --from-json FILE` | Emit / merge tree-abstract enrichment. |
| `dummyindex context features-rename` / `features-merge` / `flow-remove` | Atomic feature/flow restructuring. |
| `dummyindex context features-list [--root DIR] --json` | Read-only: print `.context/features/INDEX.json` as JSON (`schema_version` 1). Contract: `docs/schemas/features-list.json`. |
| `dummyindex sessions list [--root DIR] [--projects-root DIR] --json` | Read-only: list Claude Code sessions (main and subagent) as JSON. |
| `dummyindex toolkit list\|show\|add\|remove\|enable\|disable\|install ... --json` | GUI JSON facade over the project toolkit (`install` is preview, then `--yes --plan-hash`). |
| `dummyindex context scaffold-feature --id ID --name "..." [--summary "..."] --file PATH...` | Atomically fold net-new files into a **new** feature (deterministic, no re-cluster). Members derived from `map/symbols.json`; rejects duplicate/`community-*` id, no file, or a file outside the repo. |
| `dummyindex context assign-files --feature ID --file PATH...` | Atomically add net-new files to an **existing** feature (members recomputed; counts/graph refreshed; enriched `spec.md`/`plan.md` preserved; already-assigned files skipped). |
| `dummyindex context unassign-files --feature ID --file PATH...` | Subtractive inverse of `assign-files`: remove files from a feature (members recomputed; enriched docs preserved). Tolerates deleted files; refuses to empty a feature (use `features-remove`). |
| `dummyindex context features-remove --feature ID [--force]` | Delete a feature whose code is gone (folder + INDEX + graph). Refuses if it still owns files on disk (live) unless `--force`. |
| `dummyindex context section-write` / `council-log` / `conventions-write` | Atomic markdown placement + council bookkeeping. |
| `dummyindex context council-batch --next [--feature ID]... [--force] [--mode light\|standard\|deep] [--cap N] [--no-tree-enrich] [--json]` | Next parallel batch of council dispatch-units (earliest incomplete stage across features); `--feature` scopes the frontier; `--force` re-councils already-complete scoped features (requires `--feature`); `--cap N` bounds the batch size. Tree enrichment is on by default — `--no-tree-enrich` opts out, `--tree-enrich` is a no-op. |
| `dummyindex context reality-check --feature ID [--demote] [--json]` | Fact-check a feature's docs against the AST. |
| `dummyindex context dev-pick --feature ID` | Resolve which stack-specialist persona authors a feature. |
| `dummyindex context refresh-indexes [path] [--root DIR]` | Rebuild `INDEX.md` + `graph.{json,html}` from disk. Preserves a curated (`INFERRED`) scan; only regenerates a seeded (`EXTRACTED`) one. |
| `dummyindex context scan-check [path] [--root DIR] [--json]` | Validate the curated codebase scan (`features/graph.json`, schema v2) — caps, node/edge kind alphabets, text lengths, unique ids, no dangling edges, bare favicon domains, `evidence` values, and `symbolRef` resolution against `symbol-graph.json` / `graph-communities.json` (absent artifacts degrade that check to a warning). Reports **every** violation with a JSON path + severity in one pass. Exits 0 clean (warnings allowed) / 1 violations / 2 nothing to check. |
| `dummyindex context graph <verb> [SYMBOL...] [--limit N] [--depth N] [--hops N] [--json]` | Query the complete symbol graph (legacy JSON or sharded storage) — bounded, `file:line`-cited answers, docstrings attached. Verbs: `callers-of` / `callees-of` / `impact` (blast radius) / `path A B` / `neighbors` / `dead-code` / `community <slug>`. Symbols resolve by node id, bare name, or `path:name` suffix; ambiguity lists candidates. |
| `dummyindex context doc-reorg guard\|list\|backup\|restore [...]` | Safety net for the destructive doc reorg. |

### Reconcile (commit-anchored update)

`.context/` tracks the commit it was last reconciled against (`meta.indexed_commit`). These keep it current **non-destructively** — no re-cluster, curated taxonomy + enrichment preserved. Procedure: `skills/council/65-reconcile.md`.

| Command | What it does |
|---------|--------------|
| `dummyindex context reconcile [path] [--root DIR] [--json]` | **Read-only** drift report since the anchor: drifted features, removed files, unassigned new files, features awaiting enrichment. `--json` for the council procedure. |
| `dummyindex context mark-enriched --feature ID` | Clear a feature's `.pending-enrichment` marker after (re-)enriching it. Set by `scaffold-feature`/`assign-files`; blocks `reconcile-stamp` while set. Idempotent. |
| `dummyindex context reconcile-stamp [path] [--root DIR] [--force] [--heal-orphaned]` | **Write boundary** — advance the anchor to HEAD once everything's reconciled. Refuses (exit 1) while unassigned files / awaiting-enrichment features remain (not on drift alone); `--force` overrides + warns; `--heal-orphaned` opts into re-baselining an orphaned (history-rewritten) anchor at HEAD with a loud warning instead of refusing. Off-git is a no-op. |
| `dummyindex context maintain plan\|begin\|next\|done\|stamp\|status [--max-features N] [--all] [--run NAME] [--json] [--root DIR]` | One-command maintenance loop over committed `.context/fleet/maintain-<ts>/` run state. `plan` prints the ordered work list with `estimate:` lines; `begin` writes RUN.md + state.json (requires `--max-features N` or `--all`); `next` prints the earliest incomplete unit (council-batch frontier semantics, resume-safe); `done --feature ID [--stage N]` ticks a unit; `stamp --feature ID` wraps `reconcile-stamp` and ticks on success; `status` reports counts/elapsed/heuristic remaining. No LLM calls — the host skill dispatches one subagent per unit. |
| `dummyindex context requirements check [--root DIR] [--json]` | Print each row of the required-setup manifest (`.context/config.toml`) with its status and fix. Exit 0 when all rows are met, 3 when one is missing. No config prints a note and exits 0. |
| `dummyindex context requirements sync [--root DIR] [--yes] [--local-only]` | Restore local files, then install trusted plugins. `--yes` approves untrusted plugins. `--local-only` installs no plugins. Exit 1 on any error. |
| `dummyindex context requirements gate [--root DIR]` | UserPromptSubmit hook. Reads the prompt on stdin. Warns while requirements are unmet. It never blocks the prompt. Always exit 0. |
| `dummyindex context requirements bypass --hours N [--root DIR]` | Mute the warning for N hours. N must be 1 to 24, else exit 2. |
| `dummyindex context upgrade [--if-stale] [--root DIR]` | Bring `.context/` to the installed CLI. It also rewrites the managed block in `.claude/CLAUDE.md` and in the active `AGENTS.md` file when the block exists. It never adds a block. `--if-stale` reads only `meta.json` and does nothing unless the stamp is older. The SessionStart hook runs `dummyindex context upgrade --if-stale`. The first line prints `dummyindex: upgraded .context/ to <version>` when something changes. The restart hint prints when an agent adapter is written. A held lock prints `upgrade in progress` and exits 0. Exit 1 when a step fails. |
| `dummyindex context restyle plan\|begin\|next\|done\|stamp\|status [--all] [--max-units N] [--force] [--run NAME] [--json] [--root DIR]` | ASD-STE100 rewrite loop over curated `features/` and `conventions/` docs. `plan` lists units with doc, strict and advice counts (read-only); `begin --all` or `begin --max-units N` snapshots the docs and refuses while a run is unfinished. `--max-units N` skips units that an earlier run of the same ruleset finished; `next` prints the next unit, its docs and brief; `done <unit>` checks a rewritten unit and exits 1 when a protected token (`path:line`, numeral, `not`) is lost; `stamp` judges all curated units across runs. It records the ruleset only when every unit is covered. A partial stamp reseeds the ratchet and prints `not stamped, N/M unit(s) covered`; `status` reports counts. No LLM calls: the host rewrites each unit. |

### Audit panel (behind `/dummyindex-audit` or `$dummyindex-audit`)

The CLI plumbing the argue-and-audit skill drives. A human runs the slash command, not these.

| Command | What it does |
|---------|--------------|
| `dummyindex context audit start --describe "..." [--scope PATH]... [--mode light\|standard\|deep] [--model ...] [--slug S] [--force] [--json]` | Scaffold `.context/audits/<slug>/` and emit the persona catalog. Codex passes `--model current` explicitly; Claude uses a configured or user-selected Claude model. |
| `dummyindex context audit show --slug S [--json]` | Report an audit's state + completed rounds + report path. |
| `dummyindex context audit-log --slug S --round N --persona P --status STATE [--note "..."]` | Append to `audits/<slug>/_debate-log.json` (debate resumption). Status: `started\|complete\|failed\|skipped`. |

### Context-hygiene GC (behind `/dummyindex-gc` or `$dummyindex-gc`)

Deterministic plumbing for the GC council sweep. `/dummyindex-gc` on Claude or `$dummyindex-gc` on Codex drives the judgment + confirmation gate. Generated docs are **deleted, never archived**. Never deletes source code.

| Command | What it does |
|---------|--------------|
| `dummyindex context gc status [--json] [--root DIR]` | Read-only sweep: every candidate under `proposals/`, `audits/` and `features/<id>/council/`, plus generated equipment. It shows their signals and the commit-throttle state (`commits_since` / anchor / threshold / `should_signal`). Exit 0. |
| `dummyindex context gc delete --kind proposal\|audit (--slug S \| --path P) [--yes \| --auto] [--allow-untracked] [--force-partial]` | Remove ONE doc workspace. Without `--yes` or `--auto` it is a dry run. The dry run lists the files that git cannot restore. `--yes` performs the user-confirmed delete. `--auto` needs no confirmation and removes only a committed, clean workspace. Refuses a sentinel / escaping / untracked target. |
| `dummyindex context gc delete --kind council --slug FEATURE-ID [--yes \| --auto] [--allow-untracked]` | Remove the drafts and critiques in `features/<id>/council/`. `_council-log.json` stays. Without `--yes` or `--auto` it is a dry run. `--auto` removes only committed, clean files. |
| `dummyindex context gc delete --kind equipment --slug S [--yes] [--force] [--root DIR]` | Remove ONE equipment item: its body, its native adapter, and its manifest entry. Without `--yes` it is a dry run. A user-modified body needs `--force`. The library entry stays, so `equip reuse` can restore it. |
| `dummyindex context gc stamp [--to SHA] [--root DIR]` | Advance the committed GC anchor (`.context/gc/state.json`) to HEAD (or `--to`). Off-git is a no-op. |
| `dummyindex context gc signal [--root DIR]` | SessionStart throttle probe: prints the one-line nudge iff commits since the anchor ≥ threshold and it hasn't already signalled this session. Always exit 0. |

### Managed doc homes

Keep internal planning docs (plans / specs / design / audits) in their managed `.context/` homes instead of straying under `docs/`.

| Command | What it does |
|---------|--------------|
| `dummyindex context migrate-docs [--root DIR] [--yes] [--force] [--json]` | Relocate stray planning docs that leaked under `docs/` into their managed homes (`.context/proposals/<slug>/` or `.context/audits/<slug>/`), preserving git history. Dry-run by default; `--yes` performs the moves; `--force` fills only missing files in an existing home. Never touches source or moves outside `docs/`. |
| `dummyindex context guard-doc-write [--root DIR]` | PreToolUse Write-guard (reads hook JSON on stdin): denies a Write that would create an internal planning doc in an unmanaged location, naming the `.context/` home it belongs in; allows everything else. Fail-open (never exit 2). Config-gated by `doc_guard_enabled`; a `doc_guard_allow` glob exempts a path. |

### Config escalation

| Command | What it does |
|---------|--------------|
| `dummyindex context wire [path] [--root DIR] [--yes]` | Interactive escalation surface for the `wired` config list: re-classifies each entry, then PROMPTS before wiring each declared-but-absent plugin. A `kind: skill` entry is surfaced as manual, never auto-wired. `--yes` auto-affirms; a non-TTY stdin without `--yes` prints the would-prompt list and exits 0 (never blocks). |

### Meta

| Command | What it does |
|---------|--------------|
| `dummyindex --version` / `-V` | Print the installed version. |
| `dummyindex --help` / `-h`, `dummyindex context --help` | Authoritative command list with flags. |
