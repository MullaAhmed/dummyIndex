# Tree abstract enrichment — spec

`confidence: INFERRED`

## Intent

Fill the `abstract` field of every `.context/tree.json` node with real prose. A PageIndex-style tree walk then reads summaries, not deterministic stubs. Ingest seeds each node with an `EXTRACTED` stub abstract. This domain plans those stubs and any `source-stale` nodes, whatever their prior confidence.

The host authoring session writes the abstracts. The domain merges them into `tree.json`.

A changed abstract or non-`INFERRED` confidence enters the update block. That block assigns `INFERRED` and clears `source-stale`. An identical abstract on an `INFERRED` node changes no labels (`dummyindex/context/domains/enrich.py:109-113`, `dummyindex/context/domains/enrich.py:264-273`). Planning and application perform filesystem I/O. Prose authoring stays outside the Python process.

## User-visible behavior

Two `dummyindex context` subcommands bracket the out-of-process LLM step.

1. **`enrich-plan [path] [--root DIR]`** walks `tree.json` top-down: project, dir, file, in-file symbol. It selects `EXTRACTED` nodes and `source-stale` nodes. It groups them into one `structure` batch plus one `file_subtree` batch per file. It migrates the context layout, then writes the work-list to `.context/cache/_enrich_plan.json`, a gitignored scratch file. The migration upgrades the managed ignore files and deletes the pre-0.21 root plan copy (`dummyindex/context/cli/enrich.py:12-51`, `dummyindex/context/build/upgrade.py:521-531`). It prints total and stub counts, a by-kind tally, and the batch count.
2. **The `/dummyindex` session authors batches** out of band. It writes one real abstract per node, one file batch at a time. Partial progress survives an interrupted session (`dummyindex/context/domains/enrich.py:3-5`).
3. **`enrich-apply [path] [--root DIR] --from-json FILE`** reads a `{node_id: abstract}` JSON object and merges it into `tree.json`. It reports the count of updated abstracts. On stderr, it warns about each `node_id` not in the tree. It exits `1` when unknown ids exist, `0` otherwise (`dummyindex/context/cli/enrich.py:54-127`).

Both verbs refuse with exit `2` when `.context/` or `tree.json` is absent (`dummyindex/context/cli/enrich.py:22-27`, `dummyindex/context/cli/enrich.py:93-98`). Both reject unknown trailing arguments with exit `2` (`dummyindex/context/cli/enrich.py:17-19`, `dummyindex/context/cli/enrich.py:74-79`). `enrich-apply` also requires an existing `--from-json` file (`dummyindex/context/cli/enrich.py:81-89`). A file that is unreadable or not valid JSON prints `not valid JSON` and exits `2` (`dummyindex/context/cli/enrich.py:100-104`). A payload that is not a `str -> str` JSON object exits `2` (`dummyindex/context/cli/enrich.py:105-112`).

**Mode gating is a skill concern, not a CLI flag.** The verbs are mode-agnostic, and planning selects the whole stub and stale set. 

The skill scopes which batches it authors. `standard` authors the `structure` batch through one architect subagent. `deep` also fans a dev out per `file_subtree` batch (`dummyindex/skills/council/52-tree-enrich.md:22-33`). Phase 4.5 runs in every mode unless the run passes `--no-tree-enrich` (`dummyindex/skills/skill.md:114`, `dummyindex/skills/skill.md:362-363`). The scope text still says `light` skips (`dummyindex/skills/skill.md:357`, `dummyindex/skills/council/52-tree-enrich.md:28`). `concerns.md` flags this contradiction.

## Contracts

The `context` dispatcher maps `ContextSubcommand.ENRICH_PLAN` to `enrich.run_plan` and `ENRICH_APPLY` to `enrich.run_apply` (`dummyindex/context/cli/__init__.py:99-100`).

Public domain functions (`dummyindex/context/domains/enrich.py`):

- `build_plan(context_dir: Path, *, now: datetime | None = None) -> EnrichPlan` walks `<context_dir>/tree.json`. It raises `FileNotFoundError` when the file is missing (`:86-173`).
- `write_plan(path: Path, plan: EnrichPlan) -> None` writes the plan JSON through a temp file and `replace`. It creates the parent dir (`:176-181`).
- `apply_updates(context_dir: Path, updates: dict[str, str]) -> ApplyResult` merges known abstracts and returns updated and unknown ids. Changed entries receive `INFERRED` and lose `source-stale` (`:198-218`, `:259-276`).

Frozen dataclasses: `EnrichNode` (`:24-34`), `EnrichBatch` (`:37-43`), `EnrichPlan` with `to_dict()` (`:46-83`) and `ApplyResult` (`:184-195`).

- **Plan** (`_enrich_plan.json`, `SCHEMA_VERSION = 1` at `:21`): `{schema_version, generated_at, context_dir, tree_path, stats, batches, nodes}`. `stats = {total_nodes, stub_nodes, by_kind}`. Each batch is `{name, kind, node_ids}`. Each node is `{node_id, kind, title, path, range, stub_abstract, evidence_files}`.
- **Apply input**: a JSON object mapping string `node_id` to string `abstract`.

## Example

```
$ dummyindex context enrich-plan
context enrich-plan: wrote .context/cache/_enrich_plan.json
  total nodes: 612  stubs: 488  by_kind: {'file': 41, 'symbol': 444, 'dir': 3}
  batches: 42

$ dummyindex context enrich-apply --from-json /tmp/abstracts.json
context enrich-apply: updated 488 abstract(s) in .context/tree.json
```

A mistyped `node_id` is reported, not dropped. `apply_updates` checks it against the tree's id set (`dummyindex/context/domains/enrich.py:209-211`). `run_apply` then exits `1` and lists the unknown ids (`dummyindex/context/cli/enrich.py:119-126`). Reapplying an identical abstract to an `INFERRED` node adds no updated ID. An existing `source-stale` label then remains, and later planning selects the node. `apply_updates` still rewrites the tree file (`dummyindex/context/domains/enrich.py:213-218`).
