---
name: dummyindex-gc
description: "Run context-hygiene garbage collection for stale, superseded, or dead generated proposals and audits, with carefully bounded routing for trivially dead or broader dead code. Combines deterministic candidate signals and commit-throttle state with parallel agents that inspect `.context/` and current work, classify each candidate as keep, stale, superseded, or dead, and distinguish disposable docs from code requiring tests or a proposal. Deletes committed, clean docs without a prompt and asks before every other deletion; docs go through guarded CLI operations, trivial private code only when implementer and tester keep the suite green, and broader code goes to planning. Use for `/dummyindex-gc`, `$dummyindex-gc`, garbage-collect context, sweep stale docs, clean up dead context, or a hygiene-sweep nudge."
---

# /dummyindex-gc / $dummyindex-gc — context-hygiene GC council sweep

> **Installed from dummyindex `__VERSION__`.** Run `dummyindex --version` to confirm the CLI matches. If they diverge, diagnose with `dummyindex context check --versions` (it reports which layer is stale). Then run `/dummyindex-update` on Claude or `$dummyindex-update` on Codex to sync the CLI, skills, and this repo's wiring. The update skill is non-destructive on a curated `.context/`. Do not reach for a blunt `dummyindex install` to "fix" a version skew.

You are the **GC conductor**. Retire disposable proposals, audits and council scratch. Keep their accepted knowledge in durable homes. Delete obsolete workspaces behind the step 4 gate. Never archive transcripts or whole proposals.

## The deterministic / LLM split (read this first)

- **`dummyindex context gc` is plumbing.** Lists candidate docs, gathers objective signals, computes commit-throttle state. Runs one guarded delete on `--yes` or `--auto`. Never decides what is dead. Never confirms. Never touches source code.
- **This skill is judgment + gate.** An LLM call decides "stale / superseded / dead": does the artifact still match the code and work in flight? Not an age rule. Pass the step 4 gate. Only then run the CLI delete, or route code.

## The orchestration contract (run it in THIS order)

Seven steps, **in order**. Do not reorder. Do not skip the confirm gate. Only `--auto` deletes without a confirmation.

> **`gc status` → PageIndex walk → `--auto` dead docs → user-confirm the rest → `gc delete` (docs) / implementer+tester (trivial code) / new proposal (broad code) → `gc stamp` → reconcile-if-code.**

### 1. `gc status` — the deterministic candidate report

```bash
dummyindex context gc status --json
```

Per candidate: `{kind, slug, rel_path, status, signals, tracked, age_days, recommendation, reason}`. Top level: `summary` (counts per recommendation) and commit-throttle state (`anchor`, `commits_since`, `threshold`, `should_signal`, `anchor_orphaned`).

- `recommendation`: `delete` / `close` / `review` / `keep`. A pre-council hint, not a verdict.
- `reason`: why the hint was given.
- `kind: council`: the drafts and critiques in `features/<id>/council/`. The slug is the feature id.
- `signals`: objective tags only (`orphan-empty`, `status:done`, `checklist-partial`, `report-written`, `untracked`, `age-<n>d`, `ARCHIVED`). Not verdicts.
- `anchor_orphaned` true: anchor unknown after history rewrite. Note it. Re-baseline in step 6.

### 2. Fan out the PARALLEL council walk (dispatchable subagents)

Walk only `close`, `review`, `delete` candidates. `keep` candidates get no walk. Dispatch **one host-native subagent per candidate (or small cluster), all in one message**, so they run concurrently. Claude: `Task`. Portable host path (for example Codex): `explorer`, with `default` as fallback. Each subagent:

- Grounds in `.context/HOW_TO_USE.md`, then reads the candidate's files (`spec.md`/`plan.md`/`checklist.md` for a proposal, `report.md`/`findings/` for an audit, `council/*.md` for scratch).
- Walks PageIndex-style to find what supersedes or depends on the candidate:
  ```bash
  dummyindex context query "<the candidate's topic / feature area>" --top-k 8 --json
  ```
- Reads the current session's work. "Superseded" is session-contextual: a plan the work in flight replaced is superseded now.
- Returns one verdict, `keep` / `stale` / `superseded` / `dead`, with evidence: `path:range`, superseding slug, or fixed-findings citation. "Looks old" is noise. Drop it.



### 3. Synthesize the delete-list — three categories, then closeout

Consolidate verdicts into three dispositions. Each takes a different path in step 5:

- **Dead docs.** Council verdict `stale` / `superseded` / `dead`: orphan scaffold, superseded `plan.md`, done audit with fixed findings, `_archive/*` child, stale council scratch. Deleted through the CLI.
- **Trivially-dead code.** A 0-caller leading-`_` PRIVATE symbol that passes EVERY guard below. Cite the 0-caller claim from `.context/features/symbol-graph.json` (`calls` edges). Route to a proposal instead if it is any of:
  1. a CLI verb handler / `run(args)` reachable from the `cli/__init__.py` dispatch table.
  2. a hook entry point in the `hooks.py` / `claude_settings.py` command set (e.g. `signal`, `decide_nudge`).
  3. named in any `__all__` / re-exported public surface.
  4. a serialization round-trip member (`to_dict` / `from_dict` / `__init__`).
  5. referenced anywhere under `tests/`. First confirm `symbol-graph.json` includes `tests/`. If not, "0 callers" is blind to tests, so the graph alone never suffices.
  6. reachable by dynamic dispatch.
  Even then, removal must be **proven**, not asserted from the graph.
- **Broader / riskier dead code.** Anything not guard-passing: public symbol, multi-caller cluster that is all dead, anything unsure. Never auto-removed. Routed to a new proposal.

**Closeout and dry-run.**

- **`close` candidates and accepted `review` candidates:** run closeout. Council scratch takes none.
  1. Draft: `dummyindex context gc closeout --draft --kind proposal --slug <slug>`. Existing draft is never overwritten. Delete it to redraft.
  2. Fill transfers or discard reasons from council evidence. Empty discard reason is refused.
  3. Close: `dummyindex context gc closeout --kind proposal --slug <slug> --manifest .context/cache/gc/closeout-proposal-<slug>.json`
  4. Commit the closeout by path. It rewrites `proposal.json`, and `--auto` refuses an uncommitted change.

  Explicitly classify accepted lessons/decisions/evidence/fixtures and discarded material. The receipt must stay valid. Missing accepted units, changed fixtures, unreviewed files, or inbound durable references block deletion, even with `--force-partial`. Empty scaffolds keep their existing path. See `docs/guide/closeout.md` in the source distribution.

  After an accepted closeout, look for one reusable lesson that the work verified. Show the user the convention diff and ask. Apply it only after approval.
- **`delete` candidates:** skip closeout.
- **All candidates headed for deletion:** run the dry-run. It runs every guard and removes nothing:
  ```bash
  dummyindex context gc delete --kind proposal --slug <slug>   # dry-run: no --yes, removes nothing
  ```
  Record the verdict. A `delete` recommendation can still fail the dry-run. The table shows that verdict.

### 4. CONFIRM WITH THE USER — **non-dispatchable / human-decision**

> **This step is NOT dispatchable to a subagent.** A subagent never decides, confirms or runs a deletion.

**First, auto-delete dead docs.** Commit closeouts first. Never delete the scratch of a council that still runs. Run this for each one. No confirmation is necessary:

```bash
dummyindex context gc delete --kind proposal --slug <slug> --auto
dummyindex context gc delete --kind audit    --slug <slug> --auto
dummyindex context gc delete --kind council  --slug <feature-id> --auto
```

`--auto` removes only a committed, clean workspace, so git can restore it. It prints the restore command. Exit 2 means a guard refused. That row needs the user.

**Then confirm the rest:** refused doc rows, equipment and all code. The conductor (you, in this session) presents the batch and STOPS for an explicit "yes".

Present **one batch table** with one row per candidate:

| slug | recommendation | evidence | closeout result | dry-run verdict |
|---|---|---|---|---|

Ask for **one explicit confirmation**. The user may strike rows. Only listed rows are covered.

A dry-run line `not recoverable from git: <path>` names a file that deletion loses for good. Show those lines with their row.

Rows that need `--allow-untracked` or `--force-partial` are **excluded from the batch**. Confirm each one alone. For each, spell out what it is, why it is dead, how it is removed, and the irreversible risk. An `untracked` deletion is **permanent**. It needs the user's explicit okay on *that specific risk* before `--allow-untracked`.

An `in_progress` / `checklist-partial` proposal is delete-blocked unless the user explicitly okays `--force-partial`.

**Equipment candidates.** A `scope=task` item becomes a candidate when all refs end. That means proposal done or superseded, audit closed, or no workspace. An in-progress ref blocks it. Evidence-free db or search specialists (`review`) are candidates too. Confirm each item separately.

### 5. Execute the confirmed items, per category

- **Dead docs → CLI delete, one row at a time.** For each confirmed row:
  ```bash
  dummyindex context gc delete --kind proposal --slug <slug> --yes
  dummyindex context gc delete --kind audit    --slug <slug> --yes
  dummyindex context gc delete --kind council  --slug <feature-id> --yes
  ```
  One failure does not stop the others. A row refused at `--yes` is reported `blocked at delete`, with its reason. Add `--allow-untracked` only when the user explicitly okayed permanent deletion of that workspace. Add `--force-partial` only when the user explicitly okayed deleting that `in_progress` / `checklist-partial` proposal. Never add either speculatively. Re-deleting a gone target is an idempotent no-op (exit 0).
- **Equipment → CLI delete, one confirmed item at a time.**
  ```bash
  dummyindex context gc delete --kind equipment --slug <name> --yes
  ```
  `--force` only after that item's confirm. Library entries stay.
- **Trivially-dead code → implementer+tester (PROVE it green).** Dispatch the implementer to remove the symbol. Dispatch the tester to prove the full suite stays green. Keep the removal only if green. If anything goes red, the symbol was not dead: revert, route to a proposal.
- **Broader dead code → new proposal (never auto-removed).** Invoke `/dummyindex-plan "remove dead code: <short description>"` on Claude, or `$dummyindex-plan "remove dead code: <short description>"` on Codex.

### 6. `gc stamp` — advance the GC anchor

After the sweep report, every run, even when nothing was retired:

```bash
dummyindex context gc stamp
```

Advances the committed anchor to HEAD (or `--to <sha>`) and resets the commit-throttle counter. If step 1 flagged `anchor_orphaned`, re-baseline with `dummyindex context gc stamp --to HEAD`. Off-git, `stamp` is a no-op.

### 7. Reconcile `.context/` if code changed

If step 5's trivially-dead path changed source, reconcile per this repo's host guidance. That is `.claude/CLAUDE.md` or the active Codex project instruction file. **Do not** stop at a deterministic rebuild:

```bash
dummyindex context reconcile          # read-only: reports drift and unassigned files
```

Then follow the reconcile procedure (place / enrich each touched feature doc) and advance the anchor:

```bash
dummyindex context reconcile-stamp
```

Docs-only sweep: skip this step.

### Sweep report (chat output only, no file)

Final chat output of every run:

- counts per recommendation: `delete` / `close` / `review` / `keep`.
- closed: proposals closed out.
- deleted: rows removed. Quote the restore command of each `--auto` row.
- blocked: refused rows, each with its reason (`blocked at delete` or dry-run verdict).
- kept: rows left in place, including `keep` candidates.

Nothing to retire: write `ran, found nothing to retire`.

## Discipline (non-negotiable)

- **Confirmation gates deletion.** Only `--auto` skips it, and only for committed, clean docs. Equipment and code always need it. Untracked workspaces also need `--allow-untracked`.
- **Step 4 (user-confirm) is NOT dispatchable.** A human decision. Only the read-only PageIndex walks (step 2) and trivially-dead implementer+tester (step 5) are dispatched.
- **Never show a bare `gc delete`.** Every shown `gc delete` carries `--auto`, or `--yes` behind the confirm step. Without either it is a dry-run.
- **Delete only the genuinely dead.** Stale / superseded / dead / no-longer-useful. Not every `done` proposal. A `close` recommendation is only a hint. Council and user decide.
- **Evidence over assertion.** Every verdict cites `path:range`, a superseding slug, or a fixed-findings reference. "Looks old" is not evidence.
- **GC never edits source directly.** Step 5 routes dead code. The CLI never touches code.
- **The code wins.** Conventions and feature docs are context, not authority. When a doc and the code disagree, cite the code. The doc is itself a GC candidate.

## CLI reference (deterministic state only)

```
dummyindex context gc status [--json] [--root DIR]
    → read-only sweep report: candidates, signals, recommendation + reason,
      summary, commit-throttle state (anchor, commits_since, threshold,
      should_signal, anchor_orphaned). Exit 0.
dummyindex context gc delete --kind proposal|audit (--slug S | --path P) --yes \
    [--allow-untracked] [--force-partial] [--root DIR]
    → delete ONE generated-doc workspace dir, atomically, after user confirm.
      Guards (in order): slug-charset → sentinel-reject (_archive / leading-_ /
      . / .. / empty) → realpath containment → one whole workspace → liveness (refuse in_progress /
      checklist-partial without --force-partial) → recoverability (refuse
      untracked without --allow-untracked). Re-delete of gone dir = no-op.
      NEVER deletes source code.
dummyindex context gc delete --kind proposal|audit (--slug S | --path P) --auto [--root DIR]
    → no confirmation. Committed, clean workspace only. No override flag.
      Any refusal exits 2. Prints the git restore command.
dummyindex context gc delete --kind proposal|audit (--slug S | --path P) [--root DIR]   # dry-run: no --yes
    → same guards, prints verdict, removes NOTHING. Guard error exit 2;
      untracked refusal exit 0 (`refused`). Advisory: --yes re-runs every guard.
dummyindex context gc delete --kind council --slug <feature-id> [--yes | --auto] [--allow-untracked]
    → council drafts and critiques. Keeps _council-log.json.
dummyindex context gc closeout --kind proposal|audit --slug S (--manifest FILE | --draft) [--root DIR]
    → --draft writes .context/cache/gc/closeout-<kind>-<slug>.json. Never
      overwrites (exit 2 if it exists). A draft with an empty discard reason
      is refused by closeout until filled.
    → --manifest FILE closes the workspace from a reviewed manifest.
dummyindex context gc delete --kind equipment --slug S [--yes] [--force] [--root DIR]
    → delete ONE equipment item after per-item confirm. --force only after that confirm.
dummyindex context gc stamp [--to SHA] [--root DIR]
    → advance the committed GC anchor to HEAD (or --to SHA); resets the
      commit-throttle counter. Off-git = no-op.
dummyindex context gc signal [--json] [--root DIR]
    → Claude's SessionStart throttle probe: prints the one-line nudge iff over
      threshold or anchor orphaned, and not already signalled this session.
      Always exit 0. (The Claude hook runs this; on either host, run `gc status`.)

dummyindex context query "<topic>" [--top-k N] [--json]
    → PageIndex-style retrieval the council walk uses to find what supersedes or
      still depends on a candidate. No LLM in the loop.
```
