# Changelog

## 0.40.1 (2026-12-30)

### Fixed

- **gc:** state the running-council rule before the auto delete
- **gc:** name the council delete step in the GC skill and guides
- **gc:** delete council scratch with gc delete --kind council
- **tests:** drop dead evolve data from the import boundary test
- **restyle:** roll back the ratchets when the stamp fails and share the curated globs
- **build-loop:** record a GATE ruling under the checklist lock
- **memory:** hold context_write_lock across tier-store read-modify-write
- **logs:** lock the audit and council log appends and refuse a corrupt log
- **equip:** pass context_dir when fresh_rendered carries specialists forward
- **build-loop:** resolve the checklist root from its .context ancestor
- **cli:** say a stamp clears drift in plan-update help
- **gc:** hold the context write lock across the equipment delete config.toml read and write
- **audit:** surface a malformed config.json from resolve_model
- **proposals:** reject unknown closeout manifest keys instead of dropping them
- **features:** refuse a corrupt feature.json before an op writes
- **config:** lock the config.toml read-modify-write and write config and source-docs index atomically
- **features:** write the merge council log after releasing the lock
- **features:** refuse to rewrite the index over an unreadable feature.json
- **debt:** apply root ignore files to a scoped scan
- **requirements:** pin the gate marker to CLI and stamp, quiet unknown rows, upgrade CLI_FIX, seed no family rows without Claude
- **usage:** reject invalid enrich JSON, export transcript helpers, cap listed sessions
- **features:** lock section-write, mark-enriched and refresh-indexes
- **features:** validate feature and flow ids; guard equip lifecycle paths
- **reality-check:** resolve trusted repo root once per feature, drop dead branch
- **debt:** honour a scoped path and ignore marker lookalikes in strings
- **upgrade:** keep the upgrade lock fresh while a run is alive
- **extract:** derive collect_files extensions from the dispatch table
- **codex:** budget-check a refreshed Codex block at its real end offset
- **doc-reorg:** drop nonexistent flag hint, skip out-of-repo docs, ignore backups first
- **instructions:** write template docs through the shared atomic writer
- **docs:** shorten PROJECT.md doc advisory lines to fit the word budget
- **requirements:** gate warns, never blocks prompt
- **lock:** retry write lock on Windows PermissionError
- **bootstrap:** keep file line ending in managed block writes
- **rebuild:** skip writes that change only a timestamp
- **fleetrun:** limit PermissionError retry to Windows
- **fleetrun:** retry lock on Windows PermissionError
- **upgrade:** refresh the AGENTS.md managed block where it exists
- **gc:** unclosed defer marker, empty guard error and unlistable target stay safe
- **buildloop:** kill orphaned grandchildren of a timed-out check

### Changed

- **init:** expose finish_full_build as the public post-build step

### Documentation

- **context:** note that council candidates get only review or keep
- **context:** reconcile cli-dispatch after gc council delete
- **context:** reconcile agent-instructions after gc council delete
- **context:** reconcile gc after gc council delete
- **proposal:** tighten upgrade-path checks and close review gaps
- **context:** add the council delete step to this repo's GC playbook
- **proposal:** plan upgrade-path open findings
- keep build-dispatch routing facts in build-loop plan; re-point behavior_gate docstring
- **context:** reconcile behavior-gate after bug fixes
- **context:** reconcile managed-doc-homes after bug fixes
- **context:** reconcile gc after bug fixes
- **context:** reconcile equip after bug fixes
- **context:** reconcile cli-dispatch after bug fixes
- **context:** reconcile council after bug fixes
- **context:** reconcile feature-taxonomy after bug fixes
- **context:** reconcile maintenance after bug fixes
- **context:** reconcile install-surface after bug fixes
- **context:** reconcile source-docs after bug fixes
- **context:** reconcile required-setup after bug fixes
- **context:** reconcile index-lifecycle after bug fixes
- **context:** reconcile codex-guidance after bug fixes
- **context:** reconcile agent-instructions after bug fixes
- **context:** reconcile doc-budget after bug fixes
- **context:** reconcile session-memory after bug fixes
- **context:** reconcile proposals after bug fixes
- **context:** reconcile build-loop after bug fixes
- **context:** reconcile audit-panel after bug fixes
- **context:** reconcile usage-report after bug fixes
- **context:** reconcile tree-enrich after bug fixes
- **context:** reconcile repo-tooling after bug fixes
- **context:** reconcile reality-check after bug fixes
- **context:** reconcile preflight after bug fixes
- **context:** reconcile extraction-pipeline after bug fixes
- **context:** reconcile doc-reorg after bug fixes
- **context:** reconcile debt-ledger after bug fixes
- drop a semicolon in the reality-check skill and state closeout key refusal
- **guide:** limit mtime drift decay to features without a basis
- correct stale docstrings and skill text; drop unused advisory block and citations wrapper
- **cache:** state the single-thread precondition of build cache globals
- **instructions:** state that HOW_TO_USE and HOW_TO_NAVIGATE are pure templates
- **context:** reconcile toolkit-facade fix (anchor ac5283b)
- **context:** reconcile toolkit-facade (anchor ac5283b)
- **context:** reconcile extraction-pipeline cache clock slack (anchor ac5283b)
- **context:** reconcile doc-budget review fixes (anchor ac5283b)
- **context:** reconcile gc review fixes (anchor ac5283b)
- **context:** reconcile equip review fixes (anchor ac5283b)
- **context:** reconcile build-loop, doc-budget wording fixes (anchor ac5283b)
- **context:** reconcile usage-report (anchor ac5283b)
- **context:** reconcile tree-enrich (anchor ac5283b)
- **context:** reconcile gc (anchor ac5283b)
- **context:** reconcile equip (anchor ac5283b)
- **context:** reconcile doc-budget (anchor ac5283b)
- **context:** reconcile build-loop (anchor ac5283b)
- **context:** reconcile extraction-pipeline (anchor ac5283b)
- **context:** reconcile doc-reorg fix (anchor ac5283b)
- **context:** reconcile debt-ledger (anchor ac5283b)
- **context:** reconcile doc-reorg (anchor ac5283b)
- **context:** reconcile preflight fix (anchor ac5283b)
- **context:** reconcile reality-check (anchor ac5283b)
- **context:** fix cli-dispatch line cites (anchor ac5283b)
- **context:** reconcile agent-instructions after rebase (anchor ac5283b)
- **context:** re-stamp repo-tooling after rebase (anchor ac5283b)
- **context:** re-stamp bootstrap after rebase (anchor ac5283b)
- **context:** re-stamp index-lifecycle after rebase (anchor ac5283b)
- **context:** reconcile install-surface (anchor ac5283b)
- **context:** reconcile proposals (anchor ac5283b)
- **context:** reconcile session-memory (anchor ac5283b)
- **context:** reconcile cli-dispatch (anchor ac5283b)
- **context:** reconcile audit-panel (anchor ac5283b)
- **context:** fix repo-tooling line cites after rebase
- **context:** fix index-lifecycle line cites after rebase
- **context:** fix bootstrap line cites after rebase
- **context:** reconcile preflight (anchor ac5283b)
- **context:** fit repo-tooling spec in word budget after rebase
- **context:** fix source-docs external-doc concern (anchor ac5283b)
- **context:** fix graph-query line cites (anchor ac5283b)
- **context:** reconcile source-docs (anchor ac5283b)
- **context:** reconcile managed-doc-homes (anchor ac5283b)
- **context:** reconcile retrieval-eval (anchor ac5283b)
- **context:** reconcile context-query (anchor ac5283b)
- **context:** reconcile graph-query (anchor ac5283b)
- **context:** reconcile feature-taxonomy (anchor ac5283b)
- **context:** reconcile required-setup (anchor ac5283b)
- **context:** reconcile behavior-gate (anchor ac5283b)
- **context:** reconcile council (anchor ac5283b)
- **context:** reconcile audit-panel (anchor ac5283b)
- **context:** fix index-lifecycle line cites (anchor ac5283b)
- **context:** fix maintenance line cites (anchor ac5283b)
- **context:** fix repo-tooling line cites (anchor ac5283b)
- **context:** fix agent-instructions line cites (anchor ac5283b)
- **context:** fix codex-guidance line cites (anchor ac5283b)
- **context:** fix bootstrap line cites (anchor ac5283b)
- **context:** reconcile repo-tooling (anchor ac5283b)
- **context:** reconcile fleet (anchor ac5283b)
- **context:** reconcile codex-guidance (anchor ac5283b)
- **context:** reconcile agent-instructions (anchor ac5283b)
- **context:** reconcile bootstrap (anchor ac5283b)
- **context:** reconcile maintenance (anchor ac5283b)
- **context:** reconcile index-lifecycle (anchor ac5283b)
- **context:** align gc-context playbook with auto gc
- **agents:** refresh dummyindex managed block
- **drift-ack:** name the committed ack store

## 0.40.0 (2026-12-11)

### Added

- **buildloop:** add deferred item kind and check markers
- **buildloop:** add structural lint_items and deferred live-step exemption
- **buildloop:** bind receipts to the declared check command
- **proposals:** carry deferred items into pending_verification
- **gc:** ignore deferred items in liveness and add mark_in_progress
- **reconcile:** add per-feature doc basis module
- **drift:** commit ack store with legacy read
- **buildloop:** add build --defer, --lint and deferred-aware frontier
- **output:** rewrite unedited template docs on upgrade
- **gc:** council scratch dirs as review candidates
- **upgrade:** version-keyed migrations and needs-rewrite notes
- **check:** fail on duplicate or absent feature_id in features INDEX.json
- **cli:** report held stamp and needs-rewrite on rebuild
- **cli:** reconcile-stamp --feature verify, drift-ack lock
- **buildloop:** build --check runs the declared check itself
- **audit:** use configured model without asking
- **build:** take the sole open proposal without asking
- **gc:** delete committed clean docs without a prompt
- **gc:** drop the dogfood gate so --auto applies everywhere
- **gc:** dry-run marks files git cannot restore
- **cli:** keep the evolve verb for one release as a no-op
- **installer:** clean up retired skill families on install, uninstall and sweep
- **evolve:** remove the self-evolving subsystem
- **upgrade:** retire the local evolve cache with no backup

### Fixed

- **io:** unique tmp writes + context write lock
- **features:** derive INDEX.json from feature.json, regen docs.md, check spec line citations
- **features:** find catalog docs by repo path, not stale abs_path
- **update:** point stamp failure at context upgrade
- **update:** drop dead summary sections, sync PROJECT.md version
- **reconcile:** gate text routes to per-feature verify
- **hooks:** announce failed SessionStart upgrade
- **output:** break instructions/build import cycle
- **reconcile:** content drift per feature, owned-only removals
- **features:** backfill legacy index metadata, warn on skipped features, graph skips corrupt record
- **context:** regenerate features INDEX from feature.json; keep retrieval-eval metadata
- **refresh:** rewrite template docs, hold files.json on failure
- **build:** full build writes template docs via shared writer
- **docbudget:** widen word budget, stop oversize self-grandfathering
- **export:** content-defined shard cuts, stop git churn
- **cache:** prune stale extraction entries, unique tmp write
- **reconcile:** per-feature verify, stamp refuses on drift
- **incremental:** hold stale stamp for context upgrade
- **drift:** v2 basis rows, oldest core doc mtime, unreadable records
- **check:** say an unrecorded over-ceiling doc was not seeded
- **refresh:** regenerate feature docs and index on update
- **refresh:** mark only basis-less features as pending
- **cache:** save_cached best-effort on write failure
- **cache:** prune spares entries hit or written this build
- **cache:** prune orphan atomic-write tmp files
- **gc:** settled in_progress checklist is not in flight
- **gc:** settled in_progress proposal recommends close; deferred counts complete
- **buildloop:** refuse disposable defer; empty deferred marker stays open; find_item
- **closeout:** refuse done when every item is deferred
- **build:** --check on GATE needs --reason ruling, recorded
- **gc:** in_progress stays in flight until closeout settles it
- **templates:** keep malformed ledger entries, skip no-op ledger writes
- **features:** refresh-indexes creates a missing INDEX.json
- **features:** report a busy write lock in one line, exit 1
- **features:** scaffold checks id under the lock, cleans its half-made dir
- **build:** keep newer stamp on older CLI, report template notes
- **drift-ack:** import context_write_lock at module top
- **reconcile:** deleted owned file drifts until acked
- **reconcile:** first verify needs a doc change since anchor
- **templates:** keep hand-authored gc-context playbook on legacy path
- **gc:** budget ledger rows no longer block retirement
- **reconcile:** non-list feature files is unreadable
- **buildloop:** bare --check retries a deferred item and unparks it
- **reconcile:** drift-ack exits first verify and clears row
- **buildloop:** empty check marker does not unpark a deferred item
- **reconcile:** first verify judges docs against last source commit
- **reconcile:** legacy docs prove first verify without core doc
- **closeout:** line-ending checkout is not a change
- **reconcile:** batch git log paths in first verify
- **gc:** --auto refuses a linked proposals dir, hints --yes only for git
- **reconcile:** drift-ack hints name --path
- **gc:** delete takes one whole workspace, never a kind root
- **gc:** liveness blocks on an unreadable proposal and on any bullet's open box
- **build:** windows checks skip cmd.exe, shell syntax runs in git bash
- **gc:** --auto refuses a workspace that holds a .git
- **drift-ack:** normalize --path and refuse a path with no drift
- **reconcile:** name an unreadable feature record, not unknown feature
- **gc:** refusal hints name only flags that can delete, linked kind root refused clearly
- **reconcile:** count a doc changed in the source commit as first-verify proof
- **build:** send escaped dollar to bash, keep the direct env untouched
- **upgrade:** refresh the CLAUDE.md managed block where it exists
- **buildloop:** stop Git Bash rewriting slash arguments of checks

### Changed

- **memory:** drop the probation session-block seam
- **closeout:** remove the dead learning seam and unused lesson helpers

### Documentation

- **skills:** build close-out runs maintain stamp per feature
- **skills:** plan writes typed items, decides open questions
- **skills:** tighten build close-out maintain stamp text
- **skills:** build defers blocked and tool-failed items
- **update:** name stamp-held failure and upgrade command
- **output:** describe per-feature reconcile-stamp and basis files
- **skills:** per-feature verify in reconcile procedure
- **build:** say the CLI runs declared checks
- **gc:** commit a closeout before --auto
- **gc:** guides state the delete confirmation policy
- **skills:** replace closeout learning with the lesson habit in build and gc
- drop the evolve layer and the closeout learning sections
- **skills:** audit closes out with the lesson habit, recipe takes only discarded

## 0.39.0 (2026-12-08)

### Added

- GUI engine commands, toolkit fixes, ASD-STE100 doc standard (#30)
- ASD-STE100 doc standard

## 0.38.1 (2026-11-10)

### Fixed

- **context:** keep source-less stub nodes distinct when their ids collide

## 0.38.0 (2026-11-09)

### Added

- **release:** beta channel from development; fix upgrade hygiene; trim comments (#27)
- **release:** publish betas from development
- **check:** add --style ratchet and agent language hint
- **policy:** add three-way language policy foundations
- **equip:** wire apply --source/--yes with sourced keep, docs and skill guide
- **equip:** orchestrate seed, skills.sh and GitHub sourcing for specialists
- **equip:** add pure skill scan, rank, and sourced-body compose
- **equip:** add skill sourcing adapters, sourced lifecycle guard, overlay template
- **evolve:** add attribute and probation verbs, session-start block, probation protocol
- **probation:** route chat learning into local probation with promote and demote
- **probation:** add sync, session block and yield report
- **probation:** add pure routing, followed-check and eligibility rules
- **probation:** add state, item model and local store units
- **plugins:** ship ponytail as 4th reviewed default with default-on mandate
- **hooks:** observe evolution evidence from an async Stop hook
- **observe:** add stage-2 attribution API and rewire scan_hosts
- **cli:** gc status recommendations, guarded dry-run and closeout --draft
- **observe:** add local evidence ledger and Claude transcript importer
- **gc:** nudge on orphaned anchor and fill scan recommendations
- **observe:** add keyed ids, hostile-text scan and evidence records
- **gc:** add recommend, guarded delete dry-run and closeout draft
- **knowledge-lifecycle:** wave 4 ratchet files and acceptance
- **knowledge-lifecycle:** wave 3 CLI surfaces, skill text, docs
- **knowledge-lifecycle:** wave 2 wiring
- **knowledge-lifecycle:** wave 1 standalone modules

### Fixed

- **merge:** keep fleet curated docs under ratchet after development merge
- **merge:** keep PR24 curated docs under ratchet after development merge
- **versioning:** parse and order PEP 440 pre-releases
- close gaps found by live smoke tests
- **closeout:** skip fleet run state in durable-reference scan
- **equip:** harden upstream scan against split injection markers
- **probation:** keep promoted state when the event log write fails
- **probation:** sync before promote, lock session block state, close demoted predictions
- **fleet:** in-flight units hold their paths and parallel slots
- **gc:** skip generated INDEX.md in durable refs; add recommendation scaffolding
- **guard:** check post-edit text so split citations are denied
- **equip:** reject unsafe capability ids on every platform
- **upgrade:** clean retired .context artifacts and orphan graph shards

### Changed

- **instructions:** caveman-style generated playbook bodies

### Documentation

- **context:** compress curated docs to caveman style
- **context:** reconcile fleet run-0001 features
- **context:** compress policy docs and fold in language policy
- **context:** fold specialist sourcing into equip feature docs
- **evolution:** reconcile feature docs with chat probation lifecycle
- **context:** point concerns line base at 7a70cf4
- **context:** reconcile 8 features after upgrade-hygiene + comment trim (anchor 7a70cf4)
- **gc:** recommendation-driven batch sweep in skill, playbook and spec
- **proposals:** plan fleet run units
- **context:** reconcile knowledge-lifecycle features
- **proposals:** plan knowledge-lifecycle-harness2

## 0.37.0 (2026-11-06)

Maintenance release.

## Unreleased

### Added

- **release:** a push to `development` publishes a beta (`X.Y.ZbN`) to PyPI
  as a GitHub pre-release; `pip install dummyindex` skips it unless run with
  `--pre` or pinned (`dummyindex==X.Y.ZbN`). The beta bump is pushed as a tag
  only, so `development` keeps the stable version
- **versioning:** pre-release versions (`0.38.0b1`, `a`/`rc`) parse and sort
  before their final release, so a beta CLI repairs skills and stamps
  `meta.json` like a stable one
- **setup:** shared capabilities under `.agents`, host-aware wiring repair,
  and ownership checks that preserve user edits
- **evolution:** durable proposal/audit closeout, attributable learning,
  exact-content adoption gates, and bounded native adaptive experiments
  with separate development and held-out qualification
- **buildloop:** stable task receipts and bounded handoffs; delegates receive
  remaining budgets and preserve validated edits during verification
- **query:** real-repo retrieval benchmark (`benchmarks/retrieval/`) — 54
  questions over pinned requests/flask/dummyindex checkouts with dev/holdout
  splits, hit@1/hit@3/MRR scoring, and recorded before/after results
- **query:** 50 more measured retrieval experiments (batch 2), 5 kept:
  synonym query expansion, directory-segment file matching, top-5 symbol
  contribution cap, and weight retunes — validated once on a fresh
  28-question set including pallets/click (see
  `benchmarks/retrieval/RESULTS.md`)

### Fixed

- **export:** write compact symbol graphs and split larger graphs into
  lossless, bounded shards of at most 1,000,000 bytes per file so generated
  graphs stay below GitHub's per-file size limit
- **cli:** preserve native stdout/stderr encodings and escape unsupported
  characters so CLI output survives Windows code pages (`∪` in help,
  `→` in build-wave output)
- **buildloop:** an ambiguous checklist key error now lists the matching
  candidates (index + text, capped at 5) so the retry needs no extra lookup
- **query:** file-basename signal never fired — `INDEX.json` entries carry no
  `files`, so the scorer now loads each feature's file list from its
  `feature.json`
- **query:** largest community no longer wins by mass — symbol hits are
  normalized by `1/(1+ln(1+n_symbols))` and query tokens are IDF-weighted
  across features; exact file-stem matches get a bonus. Historical branch
  benchmark results are recorded in `benchmarks/retrieval/RESULTS.md`;
  those measurements have not been rerun on the combined release branch
- **export:** graph publication now prunes superseded `symbol-graph.parts/`
  shards (current generation only, with a 600 s grace period for concurrent
  writers); the plain-JSON branch removes the parts directory. Upgraded repos
  shed accumulated orphans on the next refresh. A wrong-bytes shard is
  rewritten instead of blocking every publish, and a missing shard raises
  `GraphStorageError` naming `dummyindex context rebuild --changed`
- **upgrade:** one context-layout migration (`context/build/upgrade.py`) runs
  on install refresh, `rebuild --changed`, full builds and enrich: managed
  `.gitignore`/`.gitattributes`, the legacy root `_enrich_plan.json`, and a
  versioned retired-path registry. Retired paths (`equipment-evals/` from
  0.37.0, legacy `graph/`) are removed wholesale; non-generated files are first
  copied to `.context/_doc_backups/retired/<version>/`
- **cache:** the extraction cache is scoped to the package version
  (`cache/extraction-version`); a version change drops stale entries before
  extraction
- **meta:** the refresh stamps `dummyindex_version` last, only when the
  source-docs catalog and symbol graph landed, and never lowers it unless
  install runs with `--force-downgrade`; failed artefacts are reported with
  the fix. `PROJECT.md` no longer lags the stamp by one refresh

### Changed

- **meta:** `meta.json` schema is now 2 (v1 still loads). dummyindex 0.36 and
  0.37 cannot read an index refreshed by this release; `reconcile-stamp`
  reports "upgrade dummyindex" for a newer schema instead of suggesting ingest
- **export:** a reader holding a superseded graph manifest now fails closed
  instead of finishing (one manifest per directory)

- **equip:** remove the equipment-eval command and its coupling to harness
  evolution; use the evidence-driven evolution workflow instead
- **evolution:** agent-quality gains remain unproven; deterministic tests
  validate mechanics, and prior mixed model results remain documented

## 0.36.0 (2026-09-02)

### Added

- use generation-less model labels
- **context:** enriched manifest stamping with split fingerprint stores
- **drift:** basis-matched noise classification, drift-ack verb, json plan-update envelope
- **buildloop:** agent-tag dispatch fan-out and proposal model routing
- **maintain:** reconcile guardrails maintain loop, config schema v5, stamp auto-heal
- **fleet:** checkpointed fleet-run domain, context fleet verbs, babysitter skill
- **evolve:** self-improvement loop domain, CLI wiring, packaged skill
- **migrate:** add has_foldable_legacy_claude_md guard predicate
- **cli:** fold legacy root CLAUDE.md on bootstrap, install, rebuild

### Documentation

- **context:** deterministic backbone refresh, 14-feature recouncil, community gc-sweep
- **context:** reconcile benchmarks (anchor b1042b4)
- **context:** fold install-claude-md-migration into curated index

## 0.35.0 (2026-08-07)

### Added

- **meta-harness-alignment:** implement proxy-vs-prize framing and decision record (#12)
- remove opt-in gating from every ability
- skill-routing policy, per-turn contract reminder, and repo-adoptions R2 build
- make skill compliance feedback self-enforcing

### Fixed

- update references to ALWAYS_ON_OUTPUT_POLICY and clarify its behavior

### Documentation

- **context:** reconcile
- **context:** reconcile
- **context:** reconcile skill-routing policy into feature docs
- **context:** reconcile 9 drifted features + drain council frontier (anchor ef038c0)

## 0.34.0 (2026-07-26)

### Added

- **context:** replace the graph hairball with a curated codebase scan
- **installer:** symlink-aware single-source skill install
- **config:** update schema version to 4 and add new plugin target
- **context:** graph consumption upgrade — query verbs, ranked seed, community mid-tier, 3-tier viewer
- add caveman and adhd default plugins
- **installer:** universal multi-harness support with repair-on-reinstall
- add evaluation cases for various specialist tools with synthetic prompts

### Fixed

- **release:** detect conventional commits inside squash-merge bodies
- **graph-consumption:** close 4 audit-confirmed precision defects
- **viewer:** survive SVG geometry failure so node clicks always work
- **viewer:** defer pointer capture until drag movement — node clicks were dead
- unpin third-party default plugins so they can actually install

### Documentation

- **context:** reconcile (anchor 53eeca3)
- **context:** reconcile install-surface (anchor b247c41)
- **context:** reconcile (anchor 1921bbf)
- **context:** regenerate backbone + fix curated symbolRef after A4 extractor fix
- **context:** reconcile extraction-pipeline + graph-query docs to acd07cb
- **context:** advance reconcile anchor to 5b5a121
- correct stale council doc refs (55- -> 58-codebase-scan.md)
- **context:** reconcile feature-taxonomy (anchor 6c4144a)
- **context:** reconcile-stamp after viewer click fix (anchor c18864b)
- **context:** reconcile-stamp after pointer-capture fix (mtime-only drift)
- **context:** reconcile default plugins (anchor bc6b0e6)
- **context:** reconcile install-surface + codex-guidance (anchor e5385d3)

## Unreleased

### Added

- **context:** new `dummyindex context graph <verb>` query surface over
  `features/symbol-graph.json` — `callers-of`, `callees-of`, `impact`,
  `path`, `neighbors`, `dead-code`, `community`; bounded output with
  `file:line` citations and attached docstrings, `--json` for agents
- **context:** the codebase-scan seed is now a personalized-PageRank
  **ranked shortlist** (entry points seeded hardest, test files
  down-weighted; persisted to `features/seed-rank.json`), and rebuilds also
  emit `features/graph-communities.json` — one stable-slug card per Leiden
  community with PageRank top members; both regenerate with
  `rebuild --changed` while a curated (`INFERRED`) scan is preserved
- **scan:** schema-v2 nodes gain optional `symbolRef` (resolved by
  `scan-check` against the extraction layer) and `evidence`
  (`EXTRACTED`/`INFERRED` per node); caps raised to 120 nodes / 240 edges
- **viewer:** `graph.html` gains three tiers — curated map, community
  aggregate overview, and click-to-expand symbol neighborhoods from a
  size-capped inlined expansion index — plus distinct rendering for
  `EXTRACTED` vs `INFERRED` nodes; still a single offline file, no CDN
- **extract:** enum-keyed dispatch-dict values (`{Enum.X: module.run}`) and
  function-body imports now produce `calls`/`imports_from` edges, closing
  the false "zero callers" blind spot for `callers-of`/`dead-code`
- **cli:** add `--platform agents` as the primary, platform-agnostic
  install/uninstall selector — installs `.agents/skills/` and a managed
  `AGENTS.md` block discoverable by Codex, Cursor, Copilot CLI, OpenCode,
  Amp, Gemini CLI, Goose, Pi, Cline, and other Agent-Skills/AGENTS.md
  harnesses; `--platform codex` is now a deprecated alias that still works,
  prints one deprecation warning, and renders byte-identical skill trees
- **installer:** repair stale installed skill copies on every `dummyindex
  install` rerun (or `dummyindex-update`) — copies proven stale (an older
  `.dummyindex_version` stamp, or the legacy Codex-only preamble) are
  rewritten within the invocation's selected platform(s) and targeted scope;
  everything else is reported with a remediation hint; symlinked copies are
  refused; `~/.codex/skills` is never touched
- **cli:** add `--dedupe user|project` to remove a duplicate skill-family
  copy detected at the named scope (flag-only, no interactive prompt; never
  removes slash commands or guidance blocks)
- **cli:** add `--force-downgrade` to let repair rewrite a copy stamped
  newer than the running package version (report-only otherwise)
- **memory:** make the Headroom-derived skill-compliance feedback path live:
  SessionStart mines repeated explicit human corrections across standard and
  alternate Claude profiles into a bounded gitignored cache, and
  UserPromptSubmit applies validated feedback (including same-turn corrections
  and revocations) without storing prompt text

### Changed

- **cli:** flip `--platform`'s default from `claude` to `both` for both
  `dummyindex install` and `dummyindex uninstall` — a flagless `dummyindex
  install` now produces the universal layout (Claude Code + Codex/agents
  together: `.claude/skills`, `.agents/skills`, `CLAUDE.md`, and `AGENTS.md`)
  and a flagless `dummyindex uninstall` removes exactly what that install
  wrote. `--platform claude` or `--platform agents` remain as narrowing
  escape hatches to one host. This is a documented compatibility break with
  the previous "defaults to claude (backward compatible)" contract.
- **cli:** transitively, a flagless `--defaults`/`--no-onboarding` install
  now writes `"model": "current"` into `.context/config.json` — prior
  releases wrote `"sonnet-4.6"`, but `current` is the only model valid for a
  both-host config. Pass `--platform claude` (narrowing to Claude-only) or
  complete interactive onboarding to keep a pinned Claude model.

### Documentation

- **docs:** note that Cursor already reads `.claude/agents/` natively, so a
  repo's equipped Claude agents work in Cursor with no extra rendering

## 0.33.0 (2026-07-21)

### Added

- **codex:** add first-class Codex support

## 0.32.0 (2026-07-22)

### Added

- **codex:** install the complete skill family under `.agents/skills/`, with
  `$dummyindex*` invocation guidance and Codex subagent/tool vocabulary mapping
- **codex:** write managed active project and user-global instruction guidance
  without creating Claude hooks or settings during Codex-only setup
- **cli:** add `--platform claude|codex|both` to install, uninstall, ingest,
  `context init`, `context bootstrap`, and `context onboard`; add the
  host-neutral `--model current` choice

### Changed

- **skills:** make all eight installed skill manifests valid Agent Skills YAML
  with concise, cross-host discovery descriptions
- **onboarding:** make `context onboard --defaults` use the explicit platform
  or infer dummyindex's managed project guidance, so Codex-only repos persist
  `current` with Claude hooks off instead of Claude's baseline
- **codex:** honor `$CODEX_HOME`, system/user/trusted-project config precedence,
  configured instruction fallbacks, and `project_doc_max_bytes`
- **versions:** report the repository/user Claude and Codex skill stamps
  independently from the CLI and context-index versions

### Fixed

- **guidance:** parse only whole-line managed markers, reject malformed blocks
  before writing, preserve BOM/CRLF, file modes, symlink targets, and unrelated
  user-authored instructions during install, bootstrap, and uninstall
- **installer:** allow deliberate user-scope `~/.claude` and `~/.agents`
  directory symlinks while rejecting dangling, file, deeper managed-directory,
  and all project-scope symlink traversal
- **cli:** reject unsupported, duplicated, and missing-value options instead of
  silently swallowing them; make context bootstrap regenerate either host
- **context:** guard initialization and reconciliation failure paths so invalid
  config, guidance, or encoding cannot cause partial cross-host writes

## 0.31.0 (2026-07-02)

Maintenance release.

## 0.31.0 (2026-07-01)

### Added

- **equip:** add trigger-eval/benchmark stage + refresh generated tools on install
- **equip:** auto-vendor external skills from trusted collections
- **context:** enforce managed doc homes — migrate-docs + PreToolUse write-guard

### Changed

- **docs:** reorganise stray plans/specs/audit into .context managed homes

### Documentation

- **context:** reconcile equip eval stage + install refresh (anchor c9a72c4)
- **context:** reconcile equip feature + place vendor files (anchor a4c63fc)
- **context:** reconcile managed-doc-homes feature + refresh backbone
- **spec:** bring generated-doc-suite-redesign design onto main

## 0.30.0 (2026-06-25)

### Added

- **context:** release context-hygiene GC (doc-GC) from PR #7

## 0.29.4 (2026-06-23)

### Fixed

- **config:** heal config.wired from equipment.json so update never drops equipped plugins

### Documentation

- **context:** reconcile audit-panel, install-surface (anchor 777224a)

## 0.29.3 (2026-06-23)

### Fixed

- **config:** migrate legacy opus value + heal stale config on update

### Documentation

- **context:** advance reconcile anchor

## 0.29.2 (2026-06-23)

### Fixed

- **lint:** Documentation and code references from 'graphify' to 'dummyindex'

## 0.29.1 (2026-06-23)

### Fixed

- **ci:** repair red CI, add py3.11, wire ruff lint

### Documentation

- **context:** reconcile cli-dispatch, council, tree-enrich (anchor c990a92)

## 0.29.0 (2026-06-23)

### Added

- **cli:** interactive 'wire' command + needs-user escalation; refresh feature docs
- **cli:** wire config.wired into init/install + surface depth/wired/version in status
- **wired:** list-driven reconciler, equip write-back, OPUS_4_8 rename
- **cli:** thread --depth into audit/init/reconcile/build; delegate resolve_mode
- update model version to opus-4.8 in configuration
- **config:** v2 schema — command_depths, wired, dummyindex_version
- update model version to opus-4.8 across configuration and documentation

### Fixed

- CLAUDE.md onboarding consolidation + Stop-gate committed-modification blindness

### Documentation

- **context:** reconcile — place test_migrate.py, advance anchor to merge
- **context:** plan config-depth-wired-ux proposal

## 0.28.0 (2026-06-16)

### Added

- **plugins:** install default plugins, not just enable them

## 0.27.1 (2026-06-16)

### Fixed

- **source-docs:** render DocConfidence as value on Python 3.11+

## 0.27.0 (2026-06-16)

### Added

- **ingest:** wire superpowers by default on init (flag + config opt-out)
- **install:** wire superpowers by default on auto-init (flag + config opt-out)
- **install:** parse --no-superpowers flag
- **context:** wire_default_plugins — enable defaults into project settings.json
- **context:** default_plugins module — types, resolve_enabled, describe
- **config:** add wire_superpowers field (default true, no schema bump)

### Documentation

- **skill:** disclose default superpowers wiring + opt-out
- refine superpowers wiring spec (project-only check) + add impl plan
- spec for default superpowers plugin wiring on init

## 0.26.1 (2026-06-14)

### Fixed

- **tests:** stop packaging-hygiene guard tripping on editable-install egg-info

## 0.26.0 (2026-06-14)

### Added

- **skill:** enhance documentation for plugin and skill discovery channels
- **reconcile:** update documentation to emphasize committing index as dedicated commits
- **context:** enhance reconcile gate to discover and handle submodule contexts
- **plan:** annotate tasks with installed plugins/commands for execution
- **skill:** /dummyindex-update — one-pass update to latest GitHub version
- **cli:** hooks --global/--local + defer-check probe
- **hooks:** Stop reconcile-gate command + scope-aware install/global guard
- **cli:** context reconcile-gate verb (Stop-hook block gate)
- **context:** reconcile gate — opt-out, directive, block-once decision
- **equip:** render incomplete-playbook plugins in equip status output
- **equip:** status flags plugins wired without a usage playbook
- **equip:** require a usage playbook on plugin install (--usage-doc/--skip-usage-doc)
- **equip:** install from an explicit marketplace repo via --repo
- **council:** context council-batch --next CLI verb
- **council:** deterministic critic roster + agent-bounded cap
- **council:** next_batch frontier for dev + architect stages
- **council:** earliest-incomplete-stage frontier + per-feature readiness
- **council:** CouncilStage/CouncilMode enums + active_stages
- **equip:** plugin manager — discover/install from marketplaces + GitHub (v0.19.0)
- **equip:** generate grounded capability specialists (v0.17.0)
- **build:** execute checklist wave-by-wave — parallel dispatch of independent items (v0.18.0)
- **plan:** add lightweight critique panel to /dummyindex-plan
- **audit:** add /dummyindex-audit argue-and-audit panel (v0.16.0)
- **hooks:** print Stop + PreCompact in hooks status
- **hooks:** install Stop nudge + PreCompact breadcrumb hooks
- **memory:** CLI dispatch for nudge + breadcrumb (stdin hook JSON)
- **memory:** export nudge + breadcrumb entry points
- **memory:** gather breadcrumb facts from git + transcript
- **memory:** write_breadcrumb prepend/replace into now.md
- **memory:** breadcrumb facts + entry rendering
- **memory:** decide_nudge orchestrator + additionalContext payload
- **memory:** suppress nudge when a real handoff was saved today
- **memory:** per-session nudge suppression state
- **memory:** session-significance detection for the nudge
- **memory:** add nudge/breadcrumb verbs + auto-breadcrumb tag
- **context:** deletion ops — unassign-files + features-remove (symmetric reconcile)
- **context:** wire commit-anchored reconcile into session boundaries (Phase 4)
- **context:** commit-anchored reconcile — report, stamp boundary, marker, procedure
- **context:** scaffold-feature + assign-files atomic placement ops
- **context:** non-destructive commit-anchored rebuild (preserve enriched index)
- **build-loop:** plan auto-equips; build warns instead of silent general-purpose fallback
- **build-loop:** land grounded plan→equip→build MVP (3 parallel slices)
- **skill:** wire query shortlist + tree-enrichment into the skill flow
- **memory:** ship + install /dummyindex-remember skill
- **memory:** /dummyindex-remember skill
- **memory:** seed .context/memory/ on ingest; preserve on rebuild
- **memory:** inject memory block via existing SessionStart hook
- **memory:** wire `dummyindex context memory` subcommand
- **memory:** finalize domain public surface
- **memory:** SessionStart emit with suppress + truncation
- **memory:** idempotent tier rolling (now->recent->archive)
- **memory:** detect co-installed remember plugin
- **memory:** tier-store scaffolding (enums, models, parse, store)
- **docs:** update Context7 and GitHub protocols; enhance clarity and add new GitHub release-check protocol
- **usage:** richer /tokens — per-model rows, session timing, window %
- **doc-reorg:** gated, reversible in-place doc reorganisation
- **context:** preflight-aware, non-clobbering onboarding
- **usage:** `dummyindex usage` token reporting + bundled /tokens command
- **skills:** v0.15 MCP wiring — Context7 + Sequential Thinking
- **context:** v0.14 onboarding flow + .context/config.json
- **context:** add dev-pick CLI for stack-aware author selection
- **install:** auto-init current project when it's a git repo (v0.13.4)
- **workflow:** add push trigger for main branch in publish workflow
- **council:** guard consolidation pass against ad-hoc merges (v0.13.2)
- **viewer:** class/method nodes + usable force view
- **context:** catalog existing docs with broken-ref staleness signals
- add GitHub Actions workflow for publishing to PyPI
- **context:** consolidate dangling trivial features into real ones
- **context:** agent-derived conventions docs beyond naming
- v0.7.1 — multi-agent council, always-on hooks, retrieval brief
- Enhance feature navigation and scaffolding
- **context:** enhance CLI commands to support --root option for output directory
- **context:** PR 10 — skill also produces a knowledge graph
- skill-first UX — `dummyindex ingest <path>` + v2 SKILL.md
- **context:** PR 8 — richer agent-facing instructions
- **context:** PR 6 — end-to-end runner + incremental rebuild + eval scaffold
- **context:** PR 5 — CLAUDE.md bootstrap + INDEX.md + PROJECT.md
- **context:** PR 4 — naming convention learner
- **context:** PR 3 — PageIndex-style tree.json
- **context:** PR 2 — files.json + symbols.json maps
- **context:** PR 1 — package skeleton, CLI stubs, schemas, tests

### Fixed

- **audit:** close cross-wave integration seams found by the final review
- **docs:** align shipped skills + generated docs with the real CLI; kill destructive remedies
- **cli:** uniform --help, read-only status, stop bare-verb mutation
- **reconcile:** stop self-pollution, false all-clears, and over-eager gating
- **rebuild:** never destroy a curated index; preserve user hooks on install
- **context:** pre-commit-clean generated output, stop shipping inert templates
- **build:** item-kind-aware routing, non-dispatchable gates, binding via-tags
- **preflight:** recognize submodules, guard foreign .context ownership
- **council:** correct reality-check false positives, scoped recouncil, enum leaks
- **equip:** preserve manifest records, fix plugin discover/install, expand seeds
- **equip:** gate usage playbook on marketplace items only; resolve --usage-doc against root
- **council:** align critic-roster docs with deterministic standard mode; cover half-done critique + human CLI output
- **equip:** close trust-boundary gaps from security review
- **tests:** update path for enrich plan cache file in workflow
- **memory:** CLI rewire — local-time dates, delegate to run_breadcrumb, no usage import
- **context:** rebuild --changed must not advance indexed_commit (Model B)
- **equip:** render {proj}- name for reviewer/verify (was {stack}-) and bake format command
- **build-loop:** match tasks to agents by capability lexicon, default to implementer
- **context:** move enrich-plan work-list to cache/ and gitignore internal scratch
- **git:** recognize submodule/worktree .git files as valid repos
- **cli:** derive --help subcommand list from the enum; sync stale help text
- **equip:** scrub legacy unsuffixed hook sentinel on wire (no duplicate format hooks for upgraders)
- **equip:** evolved-item protection + frontmatter version sync
- **cli:** list every context subcommand in top-level --help
- **memory:** relocate store to .context/session-memory/ (avoid detect.py graph-indexed memory/ dir)
- **memory:** guard tier writes, strengthen tests, drop unused error
- **py310:** drop StrEnum (3.11+) for (str, Enum); gate publish on tests
- **usage:** trust CLAUDE_CODE_SESSION_ID; never report a sibling session
- **install:** purge stale companion markdowns on upgrade
- **ignore:** read .gitignore by default alongside .dummyindexignore
- **gitignore:** anchor build/ + dist/ to repo root, track new build/ packages
- **context:** write CLAUDE.md to .claude/CLAUDE.md, not project root
- **context:** keep cache inside .context/, not dummyindex-out/

### Changed

- **council-batch CLI:** guard malformed INDEX.json, require --next, fill coverage
- **council:** address review — enum over magic string, typed dicts, import hygiene, coverage
- **dev-pick:** relocate feature/manifest I/O helpers into domain layer
- nest equip domain + naming overhaul (v0.19.2)
- restructure folders — installer package, CLI subpackages, mirrored test tree (v0.19.1)
- **memory:** remove gather_breadcrumb_facts alias; build_ is the only public name
- **memory:** in-domain stdlib transcript reader; drop usage import (layering §2)
- **equip:** review cleanups — Capability enum, dead code, split CLI, per-event hook sentinel
- **build-loop:** enums for persisted alphabets, DRY write helper, wire-only equip, cross-slice consistency (python-reviewer)
- **extract:** remove broken Objective-C extractor
- **memory:** enum verbs, drop dead code, DRY, public-surface test imports + coverage
- **skills:** spec-kit sequential pipeline + persona collapse
- **context:** reshape per-feature docs to spec/plan/concerns
- remove unused semantic-cache API and dead helpers
- remove dead export/analysis code and phantom COMMUNITIES.md
- **tests:** adopt ConfidenceLevel + DocConfidence in test assertions
- structural reorg + BOS-adapted conventions

### Documentation

- **sources:** add verified catalog of installable skill/plugin/agent sources
- document reconcile-gate, --global hooks, auto_council opt-out; bump 0.23.0
- implementation plan for drift-triggered auto-council gate
- spec for always-on drift-triggered auto-council
- **equip:** council interviews for plugin usage + documents --usage-doc/--repo
- **council:** parallel-dispatch procedure; retire per-feature serial loop
- **equip:** spec + plan for mandatory plugin usage interview
- **cli:** document council-batch verb in USAGE
- implementation plan — parallel council dispatch (0.20.0)
- design spec — parallel council dispatch via CLI-driven stage batches (0.20.0)
- realign docs + shipped skills with current hook/update model (v0.15.4)
- **hooks:** update module + install() docstrings to reflect three managed hooks
- document memory nudge + breadcrumb verbs
- **plan:** auto-handoff nudge spec + implementation plan
- signify CLI commands are agent-invoked, not human-run
- add COMMANDS.md command reference + document usage/tokens across surfaces
- **cli-guide:** document the 8 missing context subcommands
- sync conventions/guide/skill markdown with the v0.15 codebase
- **readme:** fix stale intro lines (persona count, drift-hook model)
- public-facing restructure — slim README, CONTRIBUTING.md, docs/{guide,internal}
- sync README + briefs with v0.15 (two modes, build loop, session memory, equip v2)
- **lifecycle:** document the two-mode model (one-time setup vs ongoing plan/build/evolve)
- **skill:** equip v2 + build learning-loop pointers in orchestrator skill
- **equip:** v2 implementation plan (13 tasks, 3 phases)
- **equip:** v2 design — codified evolving toolkit engine (hermes-derived lifecycle)
- document query in README, correct language count, log changes
- **build-loop:** freeze seams contract + A/B/C MVP slice specs+checklists
- sync content with code, standardize openings, add index
- **build-loop:** architecture overview for the plan→equip→execute loop
- **memory:** point the orchestrator skill at session memory
- **memory:** implementation plan for session-memory subsystem
- **memory:** design spec for markdown-first session-memory subsystem
- **usage:** record the `usage` layer in CONVENTIONS + CHANGELOG
- **readme:** update to the v0.14 council model
- **brief:** redesign council to spec-kit pipeline + reconcile v0.13.5 hook model
- **roadmap:** add v0.14 — Context7 + Sequential Thinking MCP integration
- **source-docs:** widen broken-refs matcher; cap features/<id>/docs.md; update README + brief
- design brief and v0 scope for dummyIndex v2

## 0.25.0 (2026-06-12)

### Added

- **reconcile:** update documentation to emphasize committing index as dedicated commits
- **context:** enhance reconcile gate to discover and handle submodule contexts

## 0.24.0

### Added
- **Plan-time plugin annotation — `/dummyindex-plan` maps tasks to installed
  tooling.** Planning is no longer plugin-blind. A new step **"Map tasks to
  installed tooling"** (between fleshing out `plan.md` and the critique panel)
  reads the repo's installed plugins from `.context/equipment.json` + each
  `.context/equipment/<plugin>.md` usage doc, then tags each task with the
  plugin command or skill that will execute it: `— via <plugin>:<command>` for a
  plugin slash-command, `— via /<skill>` for a skill (agent-covered tasks stay
  untagged). Tagging honours each plugin's *When to use* / *When NOT to use*
  playbook. For any capability **no** installed plugin or generated specialist
  covers, the step **auto-runs `equip discover`** and installs a plugin **only
  on per-plugin user approval** (equip's trust gate + a captured `--usage-doc`).
  The same `— via` tags ride onto `checklist.md`, and the testability critic now
  flags a tag that contradicts a plugin's *When NOT to use*.
- **`/dummyindex-build` honours `— via <tool>` tags as dispatch directives.**
  When a wave item carries a tag, build routes it through that tool — the Skill
  tool for a skill, a main-session run for a slash-command a subagent can't
  invoke itself. The tag rides as plain text in the checklist item, so
  `build --next-wave` carries it through verbatim; the CLI's `agent` /
  `subagent_type` mapping is **unchanged** — the tag layers an execution
  instruction on top. Skill-only change (no Python / CLI surface).


## 0.23.0

### Added
- **Always-on, drift-triggered auto-council (Stop reconcile gate).** A new
  `dummyindex context reconcile-gate` Stop hook keeps `.context/` honest even
  when a session is driving a *different* plugin. When the index is stale after
  a substantial session, it returns a `decision: block` payload that **blocks
  the session's exit once** with a scoped directive: re-run the council for the
  drifted features (`/dummyindex --recouncil <feature>`), place any new files,
  then `reconcile-stamp`. The hook **never writes or stamps `.context/`** — the
  agent does — so the 0.13.5 invariants hold ("hooks only report; the session
  acts"; "no hook may stamp"). It is **drift-only and scoped** (no-op when
  fresh; never re-councils clean features), fires **at session end** (your work
  runs first), and is **block-once** (`stop_hook_active` guards against trapping
  the session). A trivial session is never trapped by pre-existing drift.
- **Global hook install — `dummyindex context hooks install --global`.** Writes
  the session hooks into `~/.claude/settings.json` so they fire in **every**
  session in **every** repo (self-gating on `.context/` existing +
  `dummyindex` on `PATH`). A repo's own `--local` install **overrides** the
  global one: global hook bodies carry a `defer-check` guard (new
  `hooks defer-check` exit-code probe) that yields when the repo has its own
  dummyindex hooks. `uninstall`/`status` are scope-aware (`--global`/`--local`).
- **Per-repo opt-out.** Set `"auto_council": false` in `.context/config.json`
  to disable the reconcile gate for a repo even when the global hooks are
  installed (opt-out, not opt-in — absent file/key means enabled).


## 0.22.0

### Added
- **`/dummyindex-update` sibling skill.** Update an installed dummyindex to the
  latest GitHub version in one pass, across all three layers that drift
  independently: the CLI package (a non-editable copy on `PATH`), the
  `~/.claude/skills/dummyindex*` skill family, and the current repo's wiring
  (`.claude/commands/`, the SessionStart hook, the `.context/` version stamp).
  The skill resolves the latest **release tag** on `MullaAhmed/dummyIndex`
  (falls back to `main`), detects how the CLI was installed (uv tool / pipx /
  pip `--user`) and force-reinstalls from that ref, then re-runs
  `dummyindex install` for a **non-destructive** refresh — the deterministic
  backbone rebuild only, never the council, `reconcile`, or a full re-ingest,
  so curated `.context/` taxonomy is left untouched. It verifies the version
  actually moved on every layer and surfaces the new CHANGELOG entry.
  Idempotent: a no-op when already current unless `--force`. Installed and
  removed alongside the other sibling skills; `uninstall` now also clears the
  previously-missed `dummyindex-audit` dir.


## 0.21.0 — equip: install from an explicit repo + mandatory plugin usage playbook

### Added
- **`equip install`/`discover --repo <owner>/<name>`.** Install a plugin from an
  explicitly named marketplace repo, bypassing discovery. Discovery only resolved
  marketplaces from the seed list + GitHub popularity search, so a known-but-low-
  profile repo (e.g. `opensesh/canvas-to-code`) could not be installed. Explicit
  repos are always **untrusted** (require `--yes`) and still pass the reserved-name
  impersonation guard. A fetch miss on an explicitly named repo now warns instead
  of silently degrading to "not found"; the not-found error hints `--repo`.
- **Mandatory usage playbook on plugin install.** `equip install` now requires
  `--usage-doc <path>` (an existing markdown playbook describing how the plugin is
  used in this repo) or `--skip-usage-doc` to opt out. The playbook path is
  recorded in the manifest item's `grounded_in`. The `/dummyindex-equip` council
  interviews the user (purpose / when / when-not / constraints / scope), writes
  `.context/equipment/<plugin>.md`, then installs with `--usage-doc`. The gate sits
  after the `--yes` approval check, so approval errors keep priority.
- **`equip status` flags undocumented plugins.** A marketplace plugin wired with no
  usage playbook (empty `grounded_in`) is reported as `incomplete`.

### Changed
- A relative `--usage-doc` resolves against the project root (`--root`), not the
  process CWD.


## 0.20.0 — parallel council dispatch

### Added
- **Parallel council dispatch.** `dummyindex context council-batch --next` — the
  council twin of `build --next-wave`. Computes the earliest incomplete stage
  across all non-trivial features and returns up to `--cap` dispatch-units so the
  council skill fans independent features out to parallel Task subagents instead
  of looping one feature at a time. Stages stay ordered within a feature; cross-
  feature work runs concurrently. Resumption is recomputed from the per-feature
  `_council-log.json`; failures isolate per-feature. New skill:
  `council/22-parallel-dispatch.md`.

### Changed
- `dev-pick` feature/manifest I/O helpers moved from the CLI into the `dev_pick`
  domain (`harvest_dep_tokens`, `read_feature_files`) so the council-batch domain
  can reuse them without crossing the layer boundary. CLI behaviour unchanged.
- Critic roster is now resolved deterministically by mode (light = none;
  standard = security; deep = database + security + product).


## 0.19.2 — equip nesting + naming overhaul (no behaviour change)

Internal reorganisation only; every command, flag, and artefact format is
unchanged, and all 995 tests pass before and after.

- **`context/domains/equip/` is nested by concern.** 24 flat modules become
  four subpackages — `generate/` (detect → catalog → plan → render →
  specialists), `plugins/` (marketplace, sources, discover, install_plan,
  blast_radius, vendor), `lifecycle/` (status, evolve, manifest, hashing),
  `wiring/` (hooks, safety) — with the enums/models/errors trio + constants
  at the root. The package `__init__` re-exports the same public surface.
  Jargon stems renamed in the move: `hookwire`→`wiring/hooks`,
  `lifecycle.py`→`lifecycle/status.py`, `_hash`→`lifecycle/hashing`,
  `_proposal`→`generate/proposal`.
- **No more underscore-prefixed module files.** 29 `_*.py` modules across
  cli/, installer/, pipeline/, export/, and context/ renamed to plain stems
  (privacy is expressed by the package boundary + `__init__` re-exports).
  Clarified stems while touching them: `cli/_usage.py`→`cli/help.py`,
  `build_loop/_next.py`→`waves.py`, `domains/_io.py`→`atomic_io.py`,
  `extract/_configs.py`→`language_configs.py`.
- **`run()`-shaped CLI handlers.** The historical `_cmd_<name>` /
  `_verb_<name>` handler spellings become `run` / `run_<verb>` per
  conventions §8; the dispatcher table is module-qualified (`init.run`,
  `equip.run`, …). Cross-module helpers lose their underscores
  (`resolve_context_root`, `project_slug`, `parse_install_args`, …).
- `docs/reference/01-conventions.md` §1/§3/§4/§8/§17 rewritten to match,
  including the new no-underscore-filenames rule.


## 0.19.1 — folder-structure cleanup (no behaviour change)

Internal reorganisation only; every command, flag, and artefact format is
unchanged, and all 995 tests pass before and after.

- **`dummyindex/installer/`** — the install/uninstall machinery (skill-tree
  copy, slash-command wiring, git-repo auto-init, flag parsing) moves out of
  the 702-line `__main__.py` into its own package split by concern.
  `__main__.py` is now a ~250-line wire-only dispatcher.
- **`cli/equip/` + `cli/build_loop/`** — the four `_equip_*`-prefixed CLI
  modules and the two build-loop modules become real subpackages instead of
  prefix-namespaced flat files. Public handlers re-export from each
  `__init__.py`, so imports keep working.
- **`tests/` mirrors the package** — the 57-file flat `tests/context/` is
  reorganised into `tests/cli/`, `tests/context/{build,output,domains}/`,
  with subdirectories for multi-file domains (`equip/`, `memory/`, `audit/`,
  `features/`). New `tests/paths.py` provides depth-independent fixture
  anchors. `pyproject.toml` overrides pytest's default `norecursedirs`
  (its default skips any dir named `build`, which would have silently
  dropped `tests/context/build/` from collection).
- `docs/reference/01-conventions.md` §1–§3 + §14 updated to match.


## 0.19.0 — equip as a Claude plugin manager (discover + install)

**Added: `equip` discovers and wires plugins from the marketplaces + GitHub**

- **`equip discover [QUERY]`** — searches the seed marketplaces
  (`anthropics/claude-plugins-official`, `…-community`, `knowledge-work-plugins`,
  plus community sources) and, for a query, GitHub code search; prints a ranked
  **dry-run** plan. With no query it auto-matches the detected stack's
  capabilities; nothing is written.
- **Tiered trust + blast-radius disclosure.** Every candidate shows the surfaces
  it declares — `hook` / `mcp` / `lsp` / `bin` *run code*; `agent` / `skill` /
  `command` are inert — and its trust tier (Anthropic-official = trusted). A
  code-running plugin from an untrusted source is flagged and **refused by
  `install` without `--yes`**.
- **`equip install <plugin>@<marketplace>`** wires a packaged plugin **natively**:
  adds it to `extraKnownMarketplaces` + `enabledPlugins` in
  `.claude/settings.json` (scope `project` by default; `local`/`user` available),
  with the same preserve-or-refuse + atomic-write discipline as the format hook.
- **Hybrid model.** Marketplace plugins are enabled natively; loose agents/skills
  are **vendored** (copied with a `<!-- dummyindex:installed -->` marker +
  origin-hash, lifecycle-managed like generated files). The vendoring helper and
  full lifecycle support ship now; **vendored-collection discovery** (auto-
  surfacing loose agents/skills from a repo without a `marketplace.json`) is the
  next slice.
- **Schema v3.** `EquipmentItem` gains `marketplace` / `origin_repo` /
  `origin_ref` / `mechanism`; `EquipmentSource` gains `MARKETPLACE` / `VENDORED`.
  `status` and `uninstall` now cover marketplace + vendored items (uninstall
  disables plugins, drops their marketplaces, and removes PRISTINE vendored
  files). v2 manifests load unchanged.

New modules under `context/domains/equip/`: `marketplace`, `discover`,
`blast_radius`, `install_plan`, `sources` (subprocess behind a `Runner` seam —
no live network in tests), plus `context/claude_plugins.py` (settings wiring)
and the `cli/_equip_discover.py` verb handlers.


## 0.18.0 — parallel build waves (`/dummyindex-build`)

**Changed: the build loop executes the checklist wave-by-wave instead of strictly serially**

- `checklist.md` may now group items under `## Wave N — <label>` (or `## Group N`)
  headings. Items in one wave are **mutually independent by construction** (the
  plan step only groups tasks that touch disjoint files); waves run strictly in
  order. Any other heading (e.g. the `# Checklist` title) — or no headings at
  all — keeps items serial, so **legacy flat checklists behave exactly as
  before** (every wave is a single item).
- New CLI verb: `dummyindex context build --proposal S --next-wave [--json]` —
  emits **every** unchecked item in the earliest incomplete wave, each with its
  own equipment mapping (`agent`, `subagent_type`, `fallback`), plus the shared
  grounding paths and the `equipped` flag. `--next` remains as the single-item
  serial fallback. The two verbs are mutually exclusive.
- Domain: `ChecklistItem` gains a `group` id (assigned by `parse_checklist`
  from wave headings; preserved across `flip_item`), and `next_wave()` returns
  the parallel-dispatch frontier. Waves gate on full completion — a leftover
  unchecked item in wave N blocks wave N+1.
- `/dummyindex-build` skill: drives the loop via `--next-wave`, dispatching the
  whole wave **concurrently** (one Task call per item, all in a single message),
  then verifies **each item independently** before ticking it — verify-before-tick
  is per item, never per wave. On any failure it ticks only the verified
  siblings, stops, and never starts the next wave over an incomplete one.
- `/dummyindex-plan` skill: derives `checklist.md` as ordered waves (disjoint
  files per wave; "when unsure, separate waves" — serial is always correct,
  parallel is an optimization; Acceptance items land in the final wave).

## 0.17.0 — equip generates grounded capability specialists

**Added: `equip` can now GENERATE first-class, file-backed specialist agents — not only adopt manifest-only registry pointers**

- A **specialist template family** keyed by capability ships alongside the core
  four: **db / security / performance / docs / search**
  (`skills/equip/templates/<cap>-specialist-agent.md.tmpl`). Each renders a real
  `.claude/agents/<proj>-<cap>-specialist.md` grounded in the matching `.context/`
  docs (db → `conventions/data-access.md` + `docs/SCHEMA.md` + `DECISIONS.md`;
  security → the auth/RLS docs; search → embeddings/index docs), with a tight
  `allowed-tools` set. db/search reference the project's database MCP **in prose,
  namespace-tolerant** (any `*supabase*`/`*postgres*`) — never a hardcoded tool.
- Generated specialists behave **exactly like the core four**: they carry the
  `<!-- dummyindex:generated -->` marker and a `version` + `origin_hash` +
  `grounded_in` record, and participate identically in
  `status` / `refresh` / `reset` / `patch` / `uninstall`, honoring never-clobber
  (a pre-existing user file is skipped; a `USER_MODIFIED` edit is preserved
  forever). The lifecycle matches by **name** (`<proj>-<cap>-specialist`), so
  `refresh`/`reset` reconstruct a specialist from the manifest — no schema change.
- **New CLI surface:**
  - `dummyindex context equip add-specialist <capability>` — generate one
    grounded specialist on demand (and `equip --specialist <capability>` as a flag
    on `apply`). Idempotent + additive: a later plain `equip` **preserves** every
    specialist already applied (it never silently drops one). An unknown
    capability (no template, e.g. `frontend`) is rejected with the valid list.
  - `--for-proposal S` is **upgraded**: a demanded capability a template backs is
    now **generated as a file** instead of recorded as a manifest pointer; a
    capability with no template (e.g. frontend → *Frontend Developer*) still
    **adopts** manifest-only — the unchanged fallback.
- **Capability-gap detection fix:** the proposal scanner now maps
  `rls` / `tenant` / `tenancy` / `isolation` / `rbac` to the **security**
  capability, so a migration proposal whose criticals are RLS / tenant-isolation
  (without the literal word "security") yields a security specialist. The
  build-loop task→capability lexicon gained the same terms plus the new `search`
  capability.
- **Coverage policy** (`equip/adopt.py:resolve_coverage`) is now explicit:
  per capability, a covering **project agent is adopted first** (it's not a gap),
  else a **template generates**, else a **registry specialist is adopted**, else
  the gap falls to the generic implementer. An explicit `add-specialist` ask
  **forces generation**, bypassing the project-agent preference.
- **No `equipment.json` schema change** (stays **v2**): generated specialists use
  the existing item fields (`source` / `version` / `origin_hash` / `grounded_in` /
  `subagent_type`), so existing repos with only the core four are unaffected — no
  forced re-render, no migration needed.
- Revised the skill principle: a specialist backed by a real, grounded `.context/`
  capability template is **not** speculative; only un-grounded, no-evidence,
  no-template generation stays forbidden. `/dummyindex-equip` SKILL.md and the
  `--help` text now document the **generated-vs-adopted** distinction and the new
  verb.

## 0.16.0 — argue-and-audit panel (`/dummyindex-audit`)

**Added: on-demand adversarial audit — a task-dependent panel of agents that argue findings to consensus**

- New sibling skill `/dummyindex-audit "<description>"`. Give it a free-text
  request ("audit the auth flow for security holes", "is this cache layer
  correct?") and it scaffolds `.context/audits/<slug>/`, picks a **task-dependent**
  panel from a persona catalog (the auditors depend on what you asked — not a
  fixed roster), runs an **adversarial debate** (independent findings → up to
  **3 rebuttal rounds, stopping early on agreement**), then synthesizes a ranked,
  verdict-tagged `report.md`. Auditors read the **real source**, not `plan.md`.
- New CLI surface (deterministic plumbing only — the orchestration lives in the
  skill markdown):
  - `dummyindex context audit start --describe "..." [--scope PATH]... [--mode light|standard|deep] [--model ...] [--slug S] [--force] [--json]`
    — scaffold the workspace (`audit.json`, `description.md`, `catalog.json`,
    `findings/`) and emit the persona catalog. The model is **never silently
    defaulted** — required unless `.context/config.json` provides one.
  - `dummyindex context audit show --slug S [--json]` — report state + completed
    rounds + report path.
  - `dummyindex context audit-log --slug S --round N --persona P --status STATE`
    — debate resumption log (`started|complete|failed|skipped`).
- Ships **seven auditor personas** under `skills/audit/agents/` (correctness,
  security, performance, maintainability, architecture, tests, data-integrity),
  each a thin wrapper setting a real Claude Code `subagent_type`.
- Does **not** require a full `.context/` index — an audit can run on any repo;
  it grounds in `.context/conventions/*` and feature docs only when present.
- Install: the sibling-skill installer now ships each skill's companion subtree
  (equip's `templates/`, audit's `agents/`), not just `SKILL.md`.


## 0.15.4 — documentation accuracy pass

**Fixed: docs + shipped skill markdown corrected to match the current hook and update model**

- The managed `CLAUDE.md` block (generated by `context/output/bootstrap.py`) no
  longer claims the index "auto-refreshes on commit/edit". It now states the
  index is updated explicitly — `rebuild --changed` for the deterministic
  backbone, `reconcile` to fold new/changed code into the curated taxonomy — and
  that the SessionStart hook only *reports* drift.
- Hook count corrected across the guide (`01-purpose`, `03-architecture`,
  `07-cli`, `09-lifecycle`), `COMMANDS.md`, and `reference/01-conventions.md`:
  the core install wires **three** Claude hooks (SessionStart drift report, Stop
  handoff nudge, PreCompact breadcrumb), none of which rebuild the index —
  earlier docs said "one hook (v0.13.5)".
- Removed the false "LLM-driven extraction for the rest / no language is
  unsupported" claim: extraction is tree-sitter + regex only; languages outside
  the supported set are skipped (LLM extraction remains roadmapped).
- `SECURITY.md`: the graph-viewer XSS mitigation now documents the real
  client-side `escapeHtml()` + D3 `.text()` path (the old `sanitize_label`/pyvis
  embed was removed in v0.6); stale module names (`pipeline.io.detect`) and the
  supported-versions table refreshed.
- The onboarding "auto-refresh hook" preference is renamed "session hooks" in
  the skill prose; the `DUMMYINDEX_AUTO_REFRESH` sentinel constant is retained
  for upgrade compatibility (documented inline).
- `council/10-structural-review.md`: dropped the anachronistic "v0.8" split
  label and scoped the merge note to `features-merge`'s actual remit
  (trivial-feature consolidation).
- Roadmap records the post-v0.15 commit-anchored reconcile + auto-handoff hooks.

## 0.15.2 — non-destructive commit-anchored rebuild

**Fixed: `rebuild --changed` no longer re-clusters or re-stubs an enriched index**

- Previously any source change made `rebuild --changed` fall through to a
  full `build_all`, which re-ran deterministic community detection,
  overwrote `features/INDEX.json` with generic `community-N` stubs
  (orphaning the council's curated feature folders), regenerated
  `tree.json` (losing enriched abstracts), and re-stubbed every
  `features/<id>/spec.md`. On an enriched repo this was silent data loss.
- `rebuild --changed` now detects a curated/enriched index (any feature
  whose `feature_id` is not `community-*`, or whose `confidence` is
  `INFERRED`) and takes a **non-destructive** path: it refreshes only the
  purely-deterministic, enrichment-free artefacts (`map/files.json`,
  `map/symbols.json`, `conventions/naming.{json,md}`,
  `source-docs/INDEX.{json,md}`, `features/symbol-graph.json`) and never
  re-clusters, never regenerates `tree.json`, and never overwrites a
  per-feature `spec.md` or the council-authored `conventions/*.md`. It then
  prints a reconcile report (drifted features + unassigned new files) and a
  pointer to `/dummyindex --recouncil`.
- A fresh deterministic-only index (all `community-*` / `EXTRACTED`) has
  nothing enriched to lose, so it still full-builds on `--changed`.

**Added**

- `meta.json` records `indexed_commit` — the git HEAD SHA the index was
  built against (`null`/absent off-git). Additive and optional; no schema
  bump, so older installs still read new indexes and vice-versa.
- Git-delta foundation: `context/build/git_delta.py` (`head_commit`,
  `changed_paths` — added/modified/removed since an anchor, working tree
  and untracked files included; degrades to `None`, never raises) and
  `context/build/reconcile.py` (`compute_reconcile_report` — read-only
  mapping of changed/removed paths to owning features and net-new paths to
  unassigned). Detection only; never writes, never decides taxonomy.
- `rebuild --full` flag forces the old full re-cluster regardless,
  printing a prominent warning that it discards curated taxonomy +
  enrichment. The destructive re-cluster is now gated behind `--full` (or a
  fresh `ingest`); the non-git / missing-anchor fallback still applies the
  enriched guard.
- Atomic placement ops — `context scaffold-feature` (create a new
  `features/<id>/` for net-new files: `feature.json` with members derived
  from `map/symbols.json`, deterministic `spec.md` stub, `docs.md`, then
  appended to `INDEX.json` + regenerated `INDEX.md`/`graph.{json,html}`) and
  `context assign-files` (add files to an existing feature, recompute
  members, refresh counts/graph, preserve the enriched `spec.md`/`plan.md`).
  Both are deterministic, validate-before-write atomic, reject reserved
  `community-*` ids / files outside the repo, and **never re-cluster** — the
  foundation for council-driven incremental placement (Phase 3) that folds
  the reconcile report's unassigned files into the curated taxonomy.

## 0.15.1 — submodule/worktree `.git` support + scratch-file hygiene (2026-06-08)

**Fixed: equip's generated `{proj}-reviewer` / `{proj}-verify` carried a `{stack}-` identifier that broke dispatch-by-name**

- `catalog.py` names the manifest item, the `subagent_type`, and the file
  path with the project slug (e.g. `backend-reviewer`,
  `backend-verify/SKILL.md`), but the templates rendered their frontmatter
  `name:` + H1 from `{{stack}}` only — so a repo with stack `python` and
  project `backend` shipped `backend-reviewer.md` carrying `name:
  python-reviewer` and `backend-verify/SKILL.md` carrying `name:
  python-verify`. Claude Code resolves agents/skills by their frontmatter
  `name:`, so the manifest's `subagent_type: backend-reviewer` (emitted by
  `build --next`) did not resolve and dispatch fell back.
- `render_template` gains a `{{proj}}` slot; the reviewer agent and verify
  skill now render their `name:` + H1 from `{{proj}}` (their prose still
  describes the real `{{stack}}`). The implementer/tester keep their
  `{{stack}}-` identifiers by design. The three-way identity — manifest
  `subagent_type` == rendered frontmatter `name` == filename stem — now
  holds for the standard generated set.
- The implementer's verify hand-off cross-reference is corrected from
  `{{stack}}-verify` to `{{proj}}-verify` (was a dangling pointer to a
  skill that does not exist under that name).
- The detected format command is now baked into the implementer agent via a
  new `{{format_command}}` slot (same `(no command detected …)` fallback as
  the other toolchain slots), so the implementer runs the repo's real
  formatter after a change. No version bump.

**Fixed: build-loop task→agent matcher routed nearly every implementation task to `general-purpose`**

- The build loop mapped a checklist item to an equipment agent by *literal*
  token overlap between the item text and each item's `capabilities` +
  `name` tokens. But capabilities are single abstract words (`implement`,
  `test`, `review`), while a real implementation task describes *what* to
  build and never says "implement" — so e.g. `app/core/mcp/server.py —
  build_mcp_server constructs FastMCP(…) and registers tools + resources`
  scored 0 against a `python-implementer` (capabilities `["implement"]`) and
  fell back to `general-purpose`. On a correctly equipped repo, essentially
  every implementation task missed its tuned agent.
- The matcher now expands each capability through a keyword **lexicon**
  (keyed off the `Capability` enum, so the capability alphabet stays
  single-source) before scoring — `implement` → `build`/`construct`/
  `register`/`module`/`server`/… — and **defaults to the implement-capable
  agent when an equipped repo's task matches no specialist**. The
  `general-purpose` fallback now fires only when the manifest is empty, or
  has items but no implement-capable one. Deterministic, stdlib-only.

**Fixed: recognise submodule/worktree `.git` files as valid repos**

- dummyindex assumed `.git` is always a directory. In git submodules and
  worktrees it's a *file* containing a `gitdir: <path>` pointer, so
  `install` printed "skipped project init" for a perfectly valid submodule
  (e.g. a backend submodule whose `.git` is a 32-byte pointer file) and
  `context preflight` reported `is_git_repo: false`.
- New pure-filesystem helpers `is_git_repo` / `resolve_git_dir` in
  `pipeline/io/git.py` (no subprocess): a repo is a `.git/` directory *or*
  a `.git` file whose first line starts with `gitdir:`. `resolve_git_dir`
  parses the pointer, resolves relative paths against the repo root, and
  follows a worktree's `commondir` to the shared git dir (where `hooks/`
  live). Malformed `.git` files are treated as not-a-repo, never raised.
- Switched install-time auto-init (`__main__`), `context preflight`
  inventory, and the legacy `git post-commit` scrub (`context hooks`) to
  the helpers. The submodule post-commit scrub now finds the hook under the
  superproject's `.git/modules/<name>/hooks` instead of silently missing it.

**Fixed: internal scratch/log artefacts no longer leak into commits**

- The enrich-plan work-list (a ~384 KB transient) moved out of the
  `.context/` root into `.context/cache/_enrich_plan.json`, where it sits
  beside the other regenerated local artefacts instead of next to committed
  docs.
- The managed `.context/.gitignore` now covers the internal scratch/log
  artefacts as bare filenames (matched at any depth, so per-feature subdirs
  are caught): `_enrich_plan.json`, `_structural-plan.json`,
  `_council-log.json`, and `_reality-check.{json,md}` — in addition to the
  existing `cache/` and `_doc_backups/`.
- The gitignore merge logic now *upgrades* an existing `.context/.gitignore`
  on rebuild: it appends only the managed patterns that are missing
  (preserving user-added lines) instead of short-circuiting the moment it
  saw `cache/`. Repos indexed by 0.15.0 pick up the new patterns on their
  next rebuild.

**Changed: plan auto-equips; build warns instead of silently falling back**

- `/dummyindex-plan` now **auto-equips** the project-tuned toolkit for the
  new proposal as its final step (`dummyindex context equip apply
  --for-proposal <slug>`, deterministic — no Task dispatch). Because
  `equip apply` is additive, never-clobber, and origin-hash baselined,
  running it on an already-equipped repo is safe and idempotent. The toolkit
  now exists by build time without a manual `/dummyindex-equip` step.
- `dummyindex context build --proposal S --next` exposes a new **`equipped`**
  flag (true iff `.context/equipment.json` exists and parsed to a manifest
  with ≥1 item) in its `--json` payload, and prints a prominent
  not-equipped warning to **stderr** in the human `--next` output when the
  repo has no equipment manifest at all. The existing `fallback` key is
  unchanged (back-compat), and the per-item `general-purpose` fallback on an
  equipped repo stays silent — only the *not-equipped* case warns.
- `/dummyindex-build` now **halts and warns** on an unequipped repo (no
  `equipment.json`), recommending `/dummyindex-equip` (or offering to equip
  for the user), instead of silently dispatching `general-purpose` for the
  whole build. A per-item `general-purpose` fallback on an equipped repo is
  still normal and silent.
- Docs corrected to match reality: **setup** builds `.context/` + hooks (+
  the CLAUDE.md block) and no longer claims to equip; **plan** auto-equips;
  **build** drives the equipped agents and warns if unequipped;
  `/dummyindex-equip` stays documented as the standalone (re)equip/evolve
  path. (README, the plan/build skill docs, `skill.md`, and
  `docs/guide/07-cli.md` + `09-lifecycle.md`.)

## 0.15.0 — session memory + the grounded build loop (2026-06-06)

**Added: session-memory subsystem (`/dummyindex-remember`)**

- Markdown-first cross-session memory at `.context/session-memory/` (tiers
  `now.md` → `recent.md` → `archive.md`, plus `core-memories.md`). Seeded by
  `ingest`, never regenerated, invisible to drift detection (regression-tested).
- New CLI `dummyindex context memory session-start|roll|init`: the SessionStart
  hook (folded into the existing sentinel entry as a second command) injects a
  HANDOFF + MEMORY block; `roll` relocates dated entries down the tiers,
  idempotently. Capture is one agent-written summary per save — no PostToolUse,
  no background LLM. Suppresses itself when the `remember` plugin's `.remember/`
  is present, so the two never double-inject.
- Ships as its own top-level skill (`/dummyindex-remember`), installed beside
  `/dummyindex`.

**Added: the build loop — plan → equip → execute (3 sibling skills)**

- dummyindex stays the spine (it never writes production code): it plans,
  equips `.context/`-grounded tooling into `.claude/`, and orchestrates; the
  generated tooling + dispatched agents do the writing. Agent dispatch is
  always skill-layer — the CLI only emits pointers.
- `/dummyindex-plan` → `dummyindex context propose`: NL feature request →
  consistency-checked `.context/proposals/<slug>/` (`proposal.json` + `spec.md`
  / `plan.md` / `checklist.md`), with a deterministic consistency scan (reuses
  `query`) citing related features + conventions.
- `/dummyindex-build` → `dummyindex context build --proposal S
  (--next|--check|--status)`: drives the proposal's checklist (verify-before-
  tick), maps each task to equipment by capability (`general-purpose`
  fallback), emits the `subagent_type` to dispatch, and closes the loop with
  `rebuild --changed`. Post-build learning step (Hermes-style triggers:
  complex-task success / error→working-path / user correction) feeds
  improvements back via `equip patch`.

**Added: Equip v2 — codified, evolving toolkit engine (`/dummyindex-equip`)**

- `dummyindex context equip` is now a full lifecycle tool:
  `apply | status | refresh | reset NAME | uninstall | patch` (+ `--dry-run`,
  `--json`, `--for-proposal S`). All policy is deterministic Python under
  `context/domains/equip/` (detect → catalog → render | adopt → apply →
  manifest v2).
- Toolchain detection: stack, frameworks, and runnable test / lint / typecheck
  / format commands (uv- and npx-aware) baked into the generated tooling.
- Standard generated set: `<stack>-implementer`, `<stack>-tester`,
  `<proj>-reviewer` agents + `<proj>-verify` skill — versioned frontmatter,
  conventions-grounded, sentinel-marked.
- Adopt-existing: project `.claude/agents/` + the dev-pick specialist registry
  recorded as `installed` manifest items with `subagent_type` for dispatch.
- Evolution mechanics (Hermes-derived): per-item **origin-hash baselines**
  (pristine / user-modified / missing — user edits are never stomped),
  **evolved-item protection** (CLI-sanctioned patches survive apply/refresh;
  only `reset` discards them), and the **patch seam** (`equip patch --item N
  --from-file F`: exact-once old/new, re-baseline, patch-version bump, artifact
  frontmatter synced to the manifest version).
- The detected formatter's PostToolUse hook is now actually wired into
  `.claude/settings.json` under a per-event sentinel
  (`DUMMYINDEX_EQUIP:<event>`), additively and preserve-or-refuse; legacy
  unsuffixed sentinels are scrubbed on upgrade. Shared settings machinery
  extracted to `context/claude_settings.py` (consumed by the drift hook too,
  behavior unchanged).
- `equipment.json` schema v2 (`subagent_type` / `version` / `origin_hash`;
  v1 manifests still load). New `Capability` enum for the persisted
  capability alphabet.

**Added: MCP wiring (Context7 + Sequential Thinking + GitHub)**

- Council procedures wire three MCP servers when the runtime exposes them —
  namespace-tolerant matching (server *family*, not one exact prefix), with
  graceful single-shot fallback so a missing server never fails a run.
  Protocols in `council/55-context7.md` + `council/56-github.md`.

**Removed: Objective-C extractor**

- The objc extractor's call-resolution pass matched tree-sitter node types
  (`selector` / `keyword_argument_list`) the installed grammar never produces, so
  it emitted **zero `calls` edges** for any Objective-C file (verified
  empirically; rust/go/julia were unaffected). Removed it wholesale rather than
  fix a language nobody relied on: the extractor is gone, `.m`/`.mm` are dropped
  from dispatch/detection/the language map, and the `tree-sitter-objc` dependency
  is removed. `.m`/`.mm` files now fall through as untracked. Tree-sitter language
  support is now 20 grammars.

**Added: skill wiring for `query` + tree enrichment**

- `dummyindex context query` is surfaced in the retrieval flow (skill markdown +
  the generated `HOW_TO_USE.md`) as a deterministic, ranked-shortlist fast-path —
  a hint for which feature(s) to open, not a replacement for the tree walk.
- `enrich-plan` / `enrich-apply` are wired into the skill as **Phase 4.5 — Tree
  enrichment**: they fill `tree.json` node abstracts (`EXTRACTED` stubs →
  `INFERRED`) so future-session retrieval reads real prose. Mode-gated; procedure
  in `council/52-tree-enrich.md`.

**Cleanup**

- Removed dead code: `pipeline/enums.py` `NodeKind` / `EdgeRelation` /
  `HIERARCHY_RELATIONS` / `INFERABLE_LEVELS` / `ConfidenceLevel.PINNED`; the unused
  `LanguageConfig.function_label_parens` / `extra_walk_fn` knobs; and
  `extract/_common.py:_resolve_name`. Fixed `_StructureIgnoreMatcher._pattern_hits`
  falling through to an implicit `None`.

**Docs**

- Standardised `docs/` + the shipped skill markdown on one `NN-topic.md` naming
  convention with uniform `# NN — Title` headers, added a `docs/README.md` index,
  and synced `reference/01-conventions.md` + the briefs with the code changes
  above. Top-level `--help` now lists every `context` subcommand.

## 0.14.1 — Python 3.10 fix + release hardening (2026-06-05)

**Fix: restore Python 3.10 support**

- `context/domains/dev_pick.py` and `context/domains/doc_reorg/enums.py` used
  `enum.StrEnum` (3.11+), so `import` crashed on Python 3.10 — the floor declared
  in `requires-python`. Switched both to the repo's `(str, Enum)` idiom (the same
  one `usage/enums.py` already documents). 0.14.0 shipped broken for 3.10
  installers; 0.14.1 is the corrected release.

**CI: only tested, release-gated artifacts reach PyPI**

- `publish.yml` now runs the full test matrix (3.10 + 3.12) before building, so a
  release that fails tests can never be published again — the root cause of the
  broken 0.14.0, whose publish step never ran the suite. Publishing now triggers
  on a GitHub Release / manual dispatch only (not every push to `main`) and passes
  `skip-existing` so a re-run never 400s on an already-published version.

**`dummyindex usage` — token reporting + bundled `/tokens` command**

- New stdlib-only `usage/` domain reads Claude Code transcripts under
  `~/.claude/projects/` and reports token counts:
  `dummyindex usage [chat|daily|session|monthly|blocks]`.
  - `chat` (default) — the current session: context window now (matches
    `/context`) with a percentage of the inferred context tier, session
    start + duration, and deduplicated cumulative totals broken down
    **per model**, with the subagent portion summarised.
  - `daily` / `session` / `monthly` / `blocks` — aggregate every project;
    `blocks` are 5-hour billing-style windows. Token-only (no USD).
- Turns are deduplicated by `(message.id|requestId)` — Claude Code rewrites
  the same assistant turn across lines, so naive summing roughly doubles the
  cumulative count. `<synthetic>` placeholder turns are excluded; subagent
  turns are attributed to their parent session.
- `install` now drops a bundled `/tokens` slash command into
  `<scope>/.claude/commands/` (removed on `uninstall`); `/tokens` runs
  `dummyindex usage`.

## 0.14.0 — Spec-kit-shaped pipeline + stack-specialist dev + onboarding (2026-05-27)

The v0.13 "five parallel personas + chairman synthesis" council is replaced
by a sequential, [spec-kit](https://github.com/github/spec-kit)-shaped pipeline
where each artifact has one author and one job. Per-feature docs collapse from
six overlapping essays to three layered docs, personas collapse from six to
three role classes, and a first-run onboarding flow captures council
preferences into a committed `.context/config.json`.

**Artifact reshape**

- Each feature now gets `spec.md` (intent / contracts / behavior — the entry
  point), `plan.md` (implementation), and `concerns.md` (risks). The old
  `README.md` / `architecture.md` / `implementation.md` / `data-model.md` /
  `security.md` / `product.md` set is retired.
- Transition-safe: drift detection, the query reader, and the source-docs
  catalog accept both the new and legacy doc names for one release; only the
  deterministic scaffold switches outright (writes `spec.md`, not `README.md`).
- Reality-check now validates `plan.md` + `concerns.md` (`spec.md` is
  intent-level and not line-checked).

**Sequential pipeline + persona collapse**

- `backbone → /specify (dev) → /plan (architect) → /critique (critics)`.
- Three role classes: a parameterised stack-specialist **dev** (FastAPI /
  Django / Spring / Node / frontend / data / AI / generic), an **architect**
  (structural-review pre-stage + per-feature `plan.md` revision), and
  concerns-only **critics** (database / security / product). The chairman and
  the standalone senior-developer persona are retired.
- New audit trail: `01-dev-draft.md`, `02-architect-notes.md`, `10-critiques.md`.
- Mode-gated critique: `light` skips it, `standard` runs one relevant critic,
  `deep` runs all relevant critics with cross-review.

**New CLI**

- `dummyindex context dev-pick --feature <id>` — deterministic, first-match
  stack-author picker; prints `{persona_id, subagent_type, framework}` JSON.
  `subagent_type` values are the exact global Claude agent names.
- `dummyindex context onboard [--defaults] --scope --mode --model
  [--hook|--no-hook] [--doc PATH]...` — persists onboarding choices. The model
  is required (never silently defaulted); `--defaults` writes the recommended
  baseline (`sonnet-4.6`).
- `dummyindex context config show` — prints the resolved `.context/config.json`.
- `dummyindex install --no-onboarding --defaults` — writes a default
  `config.json` during CI auto-init (never clobbers an existing one).

**Onboarding**

- First `/dummyindex` on a repo with no `.context/config.json` (including a
  v0.13.x upgrade) triggers a 5-question setup (scope, mode, model,
  auto-refresh hook, external docs) via the skill's `AskUserQuestion` flow,
  persisted to a committed `config.json` (choices only — never API keys).
  `/dummyindex --reconfigure` re-runs it. `config.json` carries a
  `schema_version` for forward migration.

**Skill**

- New `council/20-specify.md`, `30-plan.md`, `40-critique.md`,
  `05-onboarding.md`; new `agents/dev.md`, `critic-database.md`,
  `critic-security.md`, `critic-product.md`. Retired the stage1/2/3 markdowns
  and the chairman / senior-developer / database-engineer / security-analyst /
  product-manager persona files. `retrieval/` tree-walk and the conventions
  fan-out repointed to the new docs and personas.

## 0.13.5 — SessionStart drift hook replaces shell-side auto-refresh (2026-05-26)

The pre-0.13.5 install set up three event-driven hooks — `git post-commit`,
Claude Code `PostToolUse`, and Claude Code `SessionStart` — all of which
fired `dummyindex context rebuild --changed` in the background. That
deterministic-only refresh re-ran feature scaffolding on every edit,
producing raw `community-N/` folders next to council-enriched features,
overwriting the features `INDEX.json`, and stamping placeholder
`flow-NNN.md` files containing literal "_The `/dummyindex` skill will
rewrite this file with a plain-language narrative._" text. The skill
never runs from a shell hook, so the placeholders accumulated forever.

The fix flips the model: hooks no longer rebuild the backbone at all.
Instead, a single `SessionStart` hook surfaces drift, and the running
Claude session — which has the full context of *what* changed and *why*
— updates `.context/features/<id>/*.md` in-place.

**What changed**

- **New CLI: `dummyindex context plan-update [--root DIR]`.** Prints a
  markdown drift report to stdout: one line per feature whose source
  files have been edited since the matching `.context/features/<id>/`
  docs were last touched. Empty stdout when nothing is stale.
  Claude Code's `SessionStart` hook accepts plain stdout as
  `additionalContext`, so no JSON wrapping is needed.
- **New module: `dummyindex.context.drift`.** Implements the mtime-based
  comparison: a source file is "drifting" when its mtime is greater
  than the max mtime across that feature's prose docs
  (`architecture.md`, `data-model.md`, `implementation.md`,
  `product.md`, `security.md`, `supporting.md`). Heuristic decay: when
  the agent edits a feature doc, its mtime advances and the drift
  signal naturally goes quiet. No explicit `mark-updated` command is
  needed — file mtimes are the stamp.
- **`dummyindex.context.hooks` refactored to install only `SessionStart`.**
  The `git post-commit` template and the `PostToolUse` hook body are
  deleted. The new `SessionStart` body shells out to
  `dummyindex context plan-update`.
- **Upgrade scrub.** Running `dummyindex context hooks install` (or
  `dummyindex install` against a git repo, which calls it transitively)
  now removes any legacy `git post-commit` script we previously
  installed and any sentinel-bearing `PostToolUse` entry under
  `.claude/settings.json`. User-authored hooks (no sentinel) are left
  untouched.
- **`HookStatus` shape changed.** Only `claude_session_start` remains;
  `git_post_commit` and `claude_post_tool_use` were removed.
- **Docs:** README "Always-on auto-refresh" section retitled
  "SessionStart drift hook" with the new model explained. SKILL.md
  description, Phase 1 outputs, and final report step all updated.
  CLI usage text now lists `plan-update` and rewords the `hooks` and
  `check` entries.

**Upgrade notes**

- Run `dummyindex context hooks install` (or just `dummyindex install
  --dir <repo>`) once per project. The install will remove the legacy
  post-commit + PostToolUse entries automatically.
- If your repo's `.context/features/` has accumulated orphan
  `community-N/` folders or a clobbered `INDEX.json` from the old
  loop, the cleanest fix is `rm -rf .context && /dummyindex` — this
  PR does not auto-clean existing damage to avoid touching anything
  you may have hand-edited.
- Related bug spotted but NOT fixed in this release: `rename_feature`
  doesn't stamp `source_community_id` into the renamed `feature.json`,
  so a fresh `/dummyindex --refresh` will still produce orphan
  community folders next to renamed ones. Scheduled for its own PR.

**Tests**

19 new tests covering the drift detector and the `plan-update` CLI
(empty repo, missing `.context/`, source-newer-than-doc, doc-newer
clears drift, any-doc-suppresses-drift, one-source-two-features, decay
after a doc edit). Hook tests rewritten for the single-hook shape,
plus three legacy-scrub tests confirming the upgrade path. 373 tests
total, all passing.

## 0.13.4 — `install` auto-inits the current project (2026-05-26)

First-run friction fix: `dummyindex install` now also bootstraps the
project in one command when run from a git repo. No more separate
`install` then `ingest` then `hooks install` dance — the common case
just works.

**What changed in `install`**

After the skill copy (existing behavior, unchanged), `install` now
resolves a project candidate (`--dir PATH` if given, else CWD) and
checks for `.git/`. If present, it also runs the full project init:

- builds `.context/` (deterministic backbone via `build_all`)
- writes the managed CLAUDE.md block (`bootstrap=True`)
- installs the three auto-refresh hooks (git post-commit + Claude
  PostToolUse + Claude SessionStart)

If the candidate is not a git repo, the install prints a one-line
"skipped project init" note explaining how to run `ingest` later from
inside a project directory. Skill-only installs (e.g. `~/`) still work
silently, just without the auto-init step.

**New flag**: `--skill-only` suppresses the auto-init step when you
want to re-run the installer without touching project state (for
example, to refresh just the global skill files after upgrading).

**Why now:** the v0.13.x docs told users to run `install` then
`ingest`, but most users expected `install` to do everything. The split
existed because `install` is conceptually a global skill registration
while `ingest` is per-project — but in practice 99% of `install` runs
happen from inside the project the user wants indexed, so making
`install` notice that and do the right thing eliminates a class of
"why is `.context/` empty?" questions.

**Backwards compatibility:** the existing positional / `--dir` / `--scope`
flags are unchanged; the new auto-init behavior is purely additive. The
`_parse_install_args` return tuple grew a third element (`skill_only`);
callers that imported it directly (only `__main__.main`, plus tests)
were updated.

3 new tests added (354 total, all passing): auto-init happens when
`.git/` is present, `--skill-only` suppresses it, and the friendly
skip message fires when no `.git/` is present.

## 0.13.3 — drop legacy `dummyindex-out/` references (2026-05-26)

`.context/` is now the only output path the codebase knows about. The
`dummyindex-out/` paths were a dummyindex v1 carryover that no shipping
code path actually produced — the v2 runner already overrode every
default — but several modules still named it as their fallback. That
created two real problems: docs and defaults pointed at a folder that
never existed in user repos, and a leftover dummyindex-era directory
caused subtle skip-list behavior nobody could explain.

**Code changes**
- `pipeline/io/cache.py` — `cache_dir()` default moves from
  `<root>/dummyindex-out/cache/` to `<root>/.context/cache/`. The
  `DUMMYINDEX_CACHE_DIR` env-var override is unchanged and still wins
  over the default.
- `pipeline/io/detect.py` — `detect()`'s memory and converted-sidecar
  directories migrated from `<root>/dummyindex-out/{memory,converted}/`
  to `<root>/.context/{memory,converted}/`. Removed `"dummyindex-out"`
  from the `_SKIP_DIRS` set.
- `pipeline/io/detect.py` — deleted dead helpers `load_manifest`,
  `save_manifest`, `detect_incremental`, and the `_MANIFEST_PATH`
  constant (`dummyindex-out/manifest.json`). Zero callers anywhere in
  the package or tests; vestigial from the v1 `--update` mode that was
  retired before v2 shipped.
- `runtime/security.py` — deleted `validate_graph_path` (no callers,
  not in any `__all__`, only referenced the `dummyindex-out` path
  convention).
- `context/build/runner.py` and `pipeline/build/_common.py` — removed
  `"dummyindex-out"` from `_DOC_WALK_SKIP_DIRS` and
  `_STRUCTURE_SKIP_DIRS` respectively.
- `pipeline/extract/__init__.py` — docstring updated.

**Test changes**
- Dropped three regression guards that asserted
  `dummyindex-out/` was not created. The positive assertions that
  output lives under `.context/` (cache-dir, gitignore content, env-var
  restoration) all remain. 350 tests still pass.

**Upgrade notes**
- Callers that rely on the default cache path now write to
  `<root>/.context/cache/`. Set `DUMMYINDEX_CACHE_DIR` to opt out.
- Files previously filed into `<root>/dummyindex-out/memory/` are no
  longer picked up by `detect()`. Move them to `<root>/.context/memory/`.
- A leftover `dummyindex-out/` directory in someone's repo is no
  longer in the built-in skip lists, so `ingest` will descend into it.
  Add it to `.gitignore` or `.dummyindexignore` if you want it excluded.
- `validate_graph_path` is gone. If you were importing it from
  `dummyindex.runtime.security`, switch to a project-local equivalent
  — it was never on the public surface but the symbol was reachable.

## 0.13.2 — consolidation-pass guards (2026-05-26)

Three guards on the trivial-feature consolidation pass to stop the
failure mode where 21 parser-artifact "features" got bulk-merged into
unrelated parents under an invented `noise-absorbed` section, with no
chairman audit trail.

1. **`merge_feature` rejects unknown `--as-section` names.** A new
   `_VALID_MERGE_SECTIONS` allowlist in
   `dummyindex/context/domains/features/_constants.py` (currently
   `{"supporting"}`) is checked at the start of the merge. Ad-hoc
   section names like `noise-absorbed` are rejected before any I/O.
2. **`merge_feature` auto-appends a stage-0 chairman entry** to the
   target's `council/_council-log.json`. The audit trail can no longer
   be skipped by forgetting to run `council-log` after the merge. New
   optional `--note` flag on the CLI lets the chairman pass an explicit
   rationale; otherwise a default `merged-from:<id>` is generated.
   Backwards-compatible: existing callers that don't pass `note` keep
   working.
3. **`scaffold_features` drops empty-`__init__.py` communities** at
   ingest time. A new `_is_parser_artifact` helper in
   `builder.py` filters out Leiden communities whose only files are
   `__init__.py` and which have no entry points. Real package APIs
   that define callables in `__init__.py` are kept. This stops the
   upstream noise from ever reaching the trivial filter.

**Why:** the previous consolidation pass on an external project produced
five `noise-absorbed.md` files (a section name not in the spec), 21
features merged into 5 catch-all parents with no real call-graph
relationship to most of the source files, and no Chairman entries in
the council log for any of those decisions. The spec required Chairman
per feature, valid section names, and per-decision logging — but
nothing in the code enforced any of it. These three guards close the
gaps at the API boundary.

The procedure (`dummyindex/skills/council/filter-trivial.md`) is updated
to match: explicit "one Chairman per feature, no batching" language,
Outcome C requires recording the parent-check in the council-log note,
and the auto-log behavior of `features-merge` is documented so the
procedure and code can't drift.

5 new tests added (350 total, all passing).

## 0.13.1 — respect .gitignore by default (2026-05-26)

`dummyindex ingest` now reads `.gitignore` in addition to
`.dummyindexignore` / `.codeindexignore`. Both files are checked at the
scan root and every ancestor directory up to the git repo root, layered
together (gitignore first, dummyindex-specific last).

**Why:** running on a real repo with vendored code surfaced the bug —
364 of 405 indexed files were vendored libpostal + ad-hoc scripts
because dummyindex didn't read the project's existing `.gitignore`.
Users had to write a separate `.dummyindexignore` listing the same
patterns. With this change, the gitignore-already-knows-this case just
works; `.dummyindexignore` becomes the override for dummyindex-only
exclusions (heavy benchmark dirs you commit to git but don't want
catalogued).

Side effect: the `_load_dummyindexignore` helper now reads both files
in a single ancestor walk. Helper name kept the same to avoid public-
surface churn. Patterns are appended in load order, so a
`.dummyindexignore` near the scan root overrides a same-named pattern
in a parent `.gitignore`.

## 0.13.0 — structural reorg + symbol-aware viewer + conventions (2026-05-26)

Two big shifts in one release:

1. **Package reorganised** around an adapted form of the BOS Backend
   conventions (see "Folder layout" + "Conventions" below).
2. **Viewer rebuilt** to surface classes / functions / methods, so a
   feature's detail panel cites the exact `path:line` you need to make a
   surgical edit (see "Symbol-aware features viewer" below).

All 345 tests still pass; the public test surface is unchanged.

### Symbol-aware features viewer

The graph stopped at file-level granularity. Updates to a feature meant
"this feature touches `app/api/foo.py` somewhere" — you still had to grep
to find which class or method.

`features/graph.json` now carries the AST symbol catalog inline:

- 7 node kinds (was 4): `folder`, `file`, **`class`**, **`function`**,
  **`method`**, `feature`, `flow`. Each symbol node carries `path` +
  `range` so the viewer can deep-link.
- Edge relations gain `file → class/function` (contains),
  `class → method` (contains), `feature → symbol` (touches).
- dummyindex-on-itself goes from 293 nodes / 1,767 edges → 899 / 3,215.

Viewer changes (`features/graph.html`):

- **Detail panel** is now the surgical-update payload. Click a feature →
  "Files · classes · methods" section lists each touched file with a
  grouped list of class / function / method names, each carrying a
  `:line` suffix. "Flows" block shows each flow with its file targets.
- **Force view** gains kind-filter chips (default-on: folder, file,
  feature; default-off: class, function, method, flow). Symbols would
  otherwise overwhelm the layout on large repos.
- **Force tuning**: per-kind charge, collision radii, link distances.
- **Tooltips** include `path:line` when the node has a range.

Plumbing: `_graph_view(features, flows, symbols=None)` now optional-takes
the `map/symbols.json` payload. `builder._write_all` and
`indexes.rebuild_features_graph` both call `_load_symbols_map`. Missing
symbols.json gracefully degrades to the old file-only graph.

### Skill versioning

- `dummyindex/skills/skill.md` carries a `__VERSION__` placeholder right
  under its title. `dummyindex install` substitutes the installed package
  version at copy time, so the installed `~/.claude/skills/dummyindex/SKILL.md`
  shows "Installed from dummyindex `<version>`" at the top. The
  `.dummyindex_version` sidecar file stays for machine-readable checks.

### Folder layout

### Folder layout

- **`dummyindex/cli/`** — new top-level CLI package. The old monolithic
  `dummyindex/context/cli.py` (1,354 lines) is split into one module per
  subcommand (`init.py`, `rebuild.py`, `bootstrap.py`, `enrich.py`,
  `features.py`, `refresh.py`, `check.py`, `hooks.py`, `council.py`,
  `conventions.py`, `query.py`, `reality_check.py`) plus `_common.py`,
  `_migrate.py`, and `_usage.py`. `dispatch()` and `_resolve_context_root`
  remain the public surface.
- **`dummyindex/export/`** — promoted from `dummyindex/pipeline/export/` to
  a top-level package. Was a 2,785-line monolith; now four files
  (`__init__.py`, `_common.py`, `_html_assets.py`, `graph.py`). 2,185 lines
  of orphaned exporters (`to_obsidian`, `to_canvas`, `to_cypher`,
  `push_to_neo4j`, `to_graphml`, `to_svg`, `to_structure_*`, `to_flow_*`,
  `to_feature_*`, `attach_hyperedges`, `restore_hyperedges_from_disk`,
  `prune_dangling_edges`) **removed** — zero in-repo callers, zero tests.
  `to_json` and `to_html` remain.
- **`dummyindex/pipeline/`** internals regrouped:
  - `pipeline/io/` — `cache.py` + `detect.py` (filesystem-touching).
  - `pipeline/build/` — `__init__.py` (`build_from_json`), `structure.py`,
    `validate.py`, plus new `references.py` (textual reference detection
    split out of `structure.py`) and `_common.py` (`_rel_path` shared).
  - `pipeline/extract/` — `extract.py` (3,439 lines) split into 18 modules:
    `config.py`, `_common.py`, `_imports.py`, `_helpers.py`, `_configs.py`,
    `_generic.py`, `_python_rationale.py`, `_resolve.py`, and a
    `languages/` subpackage with one file per custom-walk language
    (Julia, Go, Rust, Zig, PowerShell, Objective-C, Elixir, Verilog,
    Blade, Dart) plus `_wrappers.py` for thin generic wrappers.
- **`dummyindex/context/`** regrouped by lifecycle phase:
  - `context/build/` — `runner.py`, `incremental.py`, `meta.py`, `maps.py`,
    `tree.py`, `graph.py`, `conventions.py`, `manifest.py`.
  - `context/output/` — `bootstrap.py`, `docs.py`, `instructions.py`,
    `viewer.py`.
  - `context/domains/` — `enrich.py`, `query.py`, `reality_check.py`,
    `council.py`, plus `features/` (was `features.py`, 1,575 lines, split
    into 10 modules) and `source_docs/` (was `source_docs.py`, 850 lines,
    split into 9 modules).
  - `context/hooks.py`, `context/enums.py`, `context/schemas/` stay top-level.

### Conventions

- **`docs/CONVENTIONS.md`** — new. Adapted form of the BOS Backend
  conventions. Codifies the domain-first folder rule, 200/400/600-line
  file-size cap, "every data class is `@dataclass(frozen=True)`" (BOS §7
  adapted: no Pydantic — no HTTP boundary justifies it), per-area enums
  rule, KISS/YAGNI/no-dangling-code, and lists the BOS sections that
  explicitly do **not** apply (HTTP endpoints, async, JWT, JSONB, tenant
  scope, soft-delete, transactions, structlog observability).

### Enums

- **`dummyindex/pipeline/enums.py`** — `ConfidenceLevel`,
  `NodeKind`, `EdgeRelation` (all `(str, Enum)` for JSON round-trip).
  Closed-alphabet lookup sets exported (`HIERARCHY_RELATIONS`,
  `INFERABLE_LEVELS`).
- **`dummyindex/context/enums.py`** — `DocConfidence`, `ContextSubcommand`,
  plus the `DOC_CONFIDENCE_ORDER` lookup dict.
- ~85 literal-string sites (`"EXTRACTED"` / `"INFERRED"` / `"AMBIGUOUS"` /
  `"high"` / `"medium"` / `"low"`) replaced with enum references across 25
  files. Comparisons, allowlists, dataclass defaults, and dict orderings
  now derive from the enum.
- `dummyindex/cli/_HANDLERS` is keyed by `ContextSubcommand` enum;
  `dispatch()` validates the incoming subcommand against the enum.

### Migration notes

- Old in-repo imports like `from dummyindex.context.bootstrap import ...`
  now live at `dummyindex.context.output.bootstrap`. Same for `runner`,
  `meta`, `maps`, `tree`, `graph`, `conventions`, `incremental`,
  `manifest` → `context/build/`; `docs`, `instructions`, `viewer` →
  `context/output/`; `enrich`, `query`, `reality_check`, `council`,
  `source_docs`, `features` → `context/domains/`.
- `from dummyindex.pipeline.detect` → `from dummyindex.pipeline.io` (re-
  exported from the `io` package's `__init__.py`).
- `from dummyindex.pipeline.export` → `from dummyindex.export`.
- `from dummyindex.context.cli` → `from dummyindex.cli`.
- The lazy `__getattr__` map in `dummyindex/__init__.py` is updated;
  external callers using `dummyindex.detect` / `dummyindex.extract` /
  `dummyindex.to_json` / etc. see no change.

## 0.12.0 — source-docs + retrieval + viewer + reality-check

Pre-release tag for testing. Will be promoted to `1.0` once exercised on real repos.

Bundles four roadmap items into one milestone:

### Source-docs catalog (new, not on the original roadmap)

- **Source-docs catalog** with explicit staleness signals. `dummyindex ingest` now scans existing prose docs (`README.md`, `CHANGELOG.md`, `ARCHITECTURE.md`, `SECURITY.md`, `BRIEF.md`, any `*.md` at the repo root, plus `docs/`, `doc/`, `ADR/`, `RFC/`) and writes `.context/source-docs/INDEX.{json,md}`. Each entry carries a `confidence` (`high` / `medium` / `low`) derived from:
  - `broken_refs` — backticked code identifiers in the doc that no longer appear in `map/symbols.json` or `map/files.json` (the strongest signal that a doc has rotted).
  - `age_bucket` — doc mtime vs newest code mtime.
- **`--docs PATH` flag** (repeatable) on `ingest` / `context init` / `context rebuild` / `context check`. Points at doc folders outside the scan root — useful when ADRs / design docs live in a sibling directory. External paths are stored as absolute and marked `is_external: true`.
- **Doc layer surfaced into existing artifacts**:
  - `PROJECT.md` gains an "Existing documentation" section with the confidence breakdown and the highest-confidence README/intro doc.
  - `architecture/overview.md` gains a "Documented architecture" subsection when matching docs exist.
  - `features/<id>/docs.md` (new file) — pointer list to catalog entries that mention a feature's files or symbols. Pointers, not copies: confidence/staleness stays in `source-docs/INDEX.md`. Capped at the top 10 matches per feature with an overflow pointer back to the catalog.
  - Council prompts (stage 1 + stage 3) now include explicit "treat doc claims as hypotheses; verify against AST" instructions.

### v0.9 — PageIndex retrieval CLI

- **`dummyindex context query "..."`** — walks `features/INDEX.json`, scores features by token overlap with `name` / `summary` / file basenames / member-symbol names, returns the top-K with cited markdown excerpts (`path:range`).
- Budget-capped output (default 2000 tokens via `--budget N`).
- Stopword filter + CamelCase/snake_case token splitting so `parse_body` matches `ParseBody`.
- Deterministic, no LLM — same JSON the agent walks manually.
- New module: `dummyindex/context/query.py`.

### v0.10 — Viewer rebuild

- **Feature-grid as the default view** in `features/graph.html`. One clickable card per feature, sorted by file_count; opens a detail panel with summary, files, flows, confidence. Scales cleanly to 200+ features (no force-directed hairball).
- **Force-directed** kept behind a toggle for repos where the layered structure is the clearer mental model.
- **Search box** across feature names + summaries + file paths; dims non-matching cards / nodes.
- Viewer HTML extracted into its own module: `dummyindex/context/viewer.py`. `features.py` lost ~225 lines of inline HTML.

### v0.11 — Reality checker

- **`dummyindex context reality-check --feature <id> [--demote] [--json]`** — pulls concrete claims from a feature's canonical docs and verifies each against the AST.
- Claim shapes recognized: `` `X` calls `Y` ``, `` `X` uses `Y` ``, `` `X` has method `Y` ``, `` `path/to/file.py:42` ``.
- Each claim: `verified` (AST agrees) / `contradicted` (AST disagrees) / `ambiguous` (symbols exist but no direct edge).
- Writes `features/<id>/_reality-check.{json,md}`.
- `--demote` flips the feature's `confidence` to `AMBIGUOUS` in `feature.json` + `INDEX.json` when contradictions exist.
- Skill phase 3.5 (between chairman synthesis and flow refinement): `dummyindex/skills/council/45-reality-check.md`.
- New module: `dummyindex/context/reality_check.py`.

### Changed

- `pipeline.detect.detect()` accepts `extra_doc_roots: list[Path] = ()`. External roots are scanned without `.dummyindexignore` lookups (those belong to the home repo).
- Drift manifest (`cache/manifest.json`) now tracks both code and in-repo docs, so doc edits show up in `dummyindex context check` and trigger `dummyindex context rebuild --changed`.
- `dummyindex.context.incremental.rebuild_changed` compares against the manifest (which has docs) instead of `map/files.json` (code only), so a README edit no longer falsely reports "no source files changed".
- Broken-references matcher is now much wider — checks against *all* tracked repo files (not just code), JSON schema keys harvested from `*.json` in the repo, a built-in framework whitelist (Claude Code tool names, hook event names, dummyindex's own `.context/` artifact filenames and field names), and basename matches against that whitelist.
- Confidence thresholds softened: `high` accepts ≤10% broken refs (was ≤5%), `low` requires both ≥40% broken refs *and* at least 4 broken refs. Protects tiny docs that cite one hypothetical identifier.

### Docs

- README, `docs/brief/04-data-model.md`, `docs/brief/05-council.md`, `docs/brief/07-cli.md`, `docs/brief/08-skill.md`, `docs/brief/11-roadmap.md` updated to describe source-docs, query CLI, new viewer, and reality-check phase.
- v0.8 (language-agnostic LLM extraction) moved to "Beyond v1" — needs a provider choice + design discussion that hasn't happened.

### Tests

- 345 tests pass (was 278 pre-source-docs).
- New: `tests/context/test_source_docs.py` (30), `tests/context/test_query.py` (14), `tests/context/test_reality_check.py` (16).

## 0.5.0 — Claude Code only

Major reset around the v2 `.context/` flow. The package now ships one purpose: index a repo for Claude Code via a deterministic CLI backbone plus an in-session LLM enrichment pass.

### Added

- `dummyindex ingest <path>` — primary entry point. Writes `<path>/.context/` (tree, maps, conventions, playbooks, graph) and a managed block in `<path>/CLAUDE.md`. Equivalent to `dummyindex context init <path>`.
- `dummyindex context enrich-plan <path>` — emits `.context/_enrich_plan.json`, an ordered work-list of tree.json nodes whose abstracts are still deterministic stubs, grouped into per-file batches.
- `dummyindex context enrich-apply <path> --from-json FILE` — merges a `{node_id: abstract}` JSON mapping into `tree.json` idempotently, bumping each touched node's `confidence` from `EXTRACTED` → `INFERRED`. Warns and exits non-zero on unknown node_ids.
- `dummyindex install --scope project [--dir PATH]` — install the Claude Code skill per-repo instead of user-global.
- `/dummyindex` skill rewrite — Claude now runs the CLI then enriches `PROJECT.md`, `architecture/overview.md`, `tree.json` abstracts, all five playbooks, and `graph/GRAPH_REPORT.md` from inside the session. The enrichment write-back goes through `dummyindex context enrich-apply` (no inline tree-mutation Python).

### Removed

- All non-Claude platform installers (Codex, OpenCode, Cursor, Gemini, Aider, Copilot, Claw, Droid, Trae, Hermes, Kiro, Antigravity, VSCode, Windows).
- The legacy v1 commands (`add`, `query`, `path`, `explain`, `update`, `watch`, `cluster-only`, `save-result`, `check-update`, `benchmark`, `serve`, `hook`).
- Dead modules: `dummyindex/runtime/{serve,ingest,hooks,transcribe,watch,manifest,run_log}.py` and `dummyindex/analysis/{flows,flow_naming,features,feature_naming,report,wiki,benchmark}.py`.
- Stale install fragments: `_PLATFORM_CONFIG`, per-platform skill files, `claude install`/`gemini install`/etc. subcommands.
- Optional-dependency extras with no surviving callers: `mcp`, `neo4j`, `pdf`, `watch`, `svg`, `office`, `video`. Only `leiden` and `dev` remain.
- `V0_SCOPE.md`, `BRIEF.md`, `ARCHITECTURE.md`, `AGENTS.md`, `.opencode/`, `evals/v0/` — superseded by this README and by the running CLI.

### Fixed

- `dummyindex-out/` references purged from the (now slimmed) installer text. Every CLAUDE.md / AGENTS.md / GEMINI.md template that survives points at `.context/`.
- `.claude/`, `.cursor/`, `.aider/`, `.kiro/`, `.trae/`, `.trae-cn/`, `.github/`, `.gitlab/`, and `.context/` are now skipped by both `pipeline.detect` and `pipeline.structure` so agent config / self-output never lands in the index.
- `tree.json` no longer carries phantom file nodes for non-code files (CLAUDE.md, README.md, configs, etc.). The v2 code paths now call `build_structure(..., include_extras=False)`; the legacy "include every file in the source layout" behavior is preserved as the default for any external caller.

### Public API

- `dummyindex/__init__.py` now lazy-exposes only the v2 surface: `detect`, `extract`, `collect_files`, `build_from_json`, `build_structure`, `cluster`, `to_json`, `to_html`. Everything else accessible via the `dummyindex.context.*` subpackage or the CLI.
