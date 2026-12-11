# Spec — Lane C update path: non-destructive upgrade rewrites template-owned docs, stamp moves last, version-keyed migrations, visible failures

## Intent

After a dummyindex CLI upgrade, an agent must bring a curated `.context/` to the new version. It must do this with one non-destructive command: `dummyindex context upgrade`. Today that does not work:

- Only the destructive full build writes `HOW_TO_USE.md`, `playbooks/*.md` and `features/HOW_TO_NAVIGATE.md` (`build/runner.py:388-404`, `domains/features/builder.py:307-309`). A curated repo never gets new guidance.
- `rebuild --changed` advances the version stamp without the upgrade pipeline (`build/incremental.py:131-137`), so `upgrade --if-stale` never runs.
- The `rebuild --changed` quick exit looks only at file hashes (`build/incremental.py:121-122`). A new CLI, or a run that failed after `map/files.json` was written (`build/enriched_refresh.py:130`), is never retried.
- No per-version migration exists, and nothing reports docs that need a manual rewrite (`build/context_upgrade.py:38-46`).
- Failures are silent or misreported. The SessionStart hook drops stderr (`hooks_requirements.py:93`). The update skill matches the wrong string (`skills/update/SKILL.md:132-134`). `PROJECT.md` keeps the old version line (`build/enriched_refresh.py:183-198`).

Who: every agent and user that upgrades dummyindex on a curated repo.

Out of scope: the GC policy, version numbers in `pyproject.toml`, the restyle globs, top `INDEX.md`. Also out of scope: the hook's baked-version fast path (`hooks_requirements.py:91`) and `features/*/docs.md`.

## Contracts

### C1 — Template-owned docs (`output/instructions.py`)

New `write_template_docs(context_dir: Path) -> TemplateDocsResult`. `TemplateDocsResult` is a frozen dataclass with `written: tuple[str, ...]` and `needs_rewrite: tuple[str, ...]` (both `.context/`-relative).

- `HOW_TO_USE.md`: always rewritten from `generate_how_to_use_md()`.
- `features/HOW_TO_NAVIGATE.md`: always rewritten from `domains/features/render._how_to_navigate_md()`, only when `context_dir / "features"` is a directory.
- `playbooks/<id>.md` for each id in `PLAYBOOK_IDS`: hash ownership. The ledger is the committed file `.context/playbooks/ownership.json`:

  ```json
  {"schema_version": 1, "playbooks": {"add-feature.md": {"file": "sha256:…", "template": "sha256:…"}}}
  ```

  `T` = hash of the current template, `D` = hash of the file on disk, `E` = the ledger entry. Hashes use `content_hash` (`domains/equip/lifecycle/hashing.py`) over text with `\r\n` replaced by `\n`.

  | Case | Action | New entry |
  |---|---|---|
  | file absent | write template | `{file: T, template: T}` |
  | `D == T` | no write | `{file: T, template: T}` |
  | no entry (legacy repo) | write template | `{file: T, template: T}` |
  | `D == E.file` (unedited since written) | write template | `{file: T, template: T}` |
  | edited, `E.template != T` | keep file; add `playbooks/<id>.md: edited copy kept; the template changed` to `needs_rewrite` | `{file: E.file, template: T}` |
  | edited, `E.template == T` | keep file, no report | unchanged |

  The report fires once per template change. A hand merge does not need to match the template to stop the report. Delete an edited playbook to take the template on the next run.
- Ledger absent: legacy, rows above apply. The ledger can be unreadable, or not a JSON object with a `playbooks` object. Then keep every existing playbook and write missing ones. Do not rewrite the ledger. Add `playbooks/ownership.json: unreadable; playbooks kept` to `needs_rewrite`.
- The ledger is written with `shared/atomic_io.write_text_atomic`, `json.dumps(..., indent=2, sort_keys=True) + "\n"`, only when its content changed. Then `playbooks/ownership.json` is in `written`.
- `write_playbook_md(path, playbook_id)` becomes an unconditional writer. `_CREATE_ONLY_PLAYBOOKS` is removed.

### C2 — One writer for every path

`build/runner._write_all` (full build) and `build/enriched_refresh.refresh_deterministic_artifacts` (used by `rebuild --changed`, `context upgrade` and the curated `install`) both call `write_template_docs`. The refresh calls it after the graph step and before the stamp. A raise is a required-artefact failure: `failed` gets `("HOW_TO_USE.md", repr(exc))` and the stamp holds. `RefreshResult` gains `needs_rewrite: tuple[str, ...] = ()`.

The refresh skips `write_template_docs` for an older CLI. This is when `dummyindex_version` is given, the stored stamp is `NEWER` than it, and `allow_downgrade` is false. An older CLI must not write older guides over newer ones. Curated docs (`features/<id>/*.md`, `features/INDEX.json`, authored `conventions/*.md`) are never written.

### C3 — Stamp moves last, only through the upgrade pipeline

- `rebuild_changed(..., dummyindex_version=V)`: `stale = V is not None and is_stale(context_dir, V)` (`build/context_upgrade.is_stale`). A stale stamp is never moved:
  - curated path: `refresh_deterministic_artifacts(..., advance_stamp=not stale)`.
  - full-build path: read the stored version first. After `build_all`, call the existing `advance_version_stamp(context_dir, stored, allow_downgrade=True)` to put the old stamp back. An unparseable stored stamp is not restored (accepted edge case).
  - `IncrementalResult` gains `stamp_held: bool = False`, true when `stale`.
- `cli/rebuild.py` prints `  version stamp held back: .context/ is older than CLI <V>; run \`dummyindex context upgrade\` to finish the upgrade.` when `stamp_held`.
- `dummyindex context upgrade` (`upgrade_project`) stays the only path that moves the stamp, after every step passed.

### C4 — Quick exit and retry

- `rebuild_changed` skips only when the hashes match, a prior baseline exists, and `stale` is false.
- `refresh_deterministic_artifacts` writes `map/files.json` (the change baseline) only after every required artefact succeeded. On a failure it does not write it, so the next `rebuild --changed` sees the change and retries. Nothing after `refresh_tree` reads `map/files.json` from disk.

### C5 — Version-keyed migrations (`build/context_upgrade.py`)

```python
@dataclass(frozen=True)
class ContextMigration:
    introduced_in: str                      # CLI version that ships it
    name: str
    apply: Callable[[Path], tuple[str, ...]]  # gets context_dir; returns needs-rewrite notes

CONTEXT_MIGRATIONS: tuple[ContextMigration, ...] = ()  # sorted by introduced_in

def pending_migrations(stored, target, registry) -> tuple[ContextMigration, ...]
```

- Pending: `compare_versions(m.introduced_in, target)` is `OLDER` or `EQUAL`, and `compare_versions(stored, m.introduced_in)` is `OLDER` or `UNKNOWN`. Order of the registry is kept.
- `_run` applies pending migrations after the hooks step and before the stamp, each through `_attempt(f"migration {m.name}", …)`. A failure holds the stamp. The next run applies every pending migration again, so each `apply` must be idempotent. `apply` may rewrite generated files. It never edits curated docs. It reports them.
- The registry ships empty: no release version can be tagged (version is parked).
- `UpgradeReport` gains `needs_rewrite: tuple[str, ...] = ()`. It holds the refresh's `needs_rewrite` plus migration notes. Each note is also added to `warnings` as `needs rewrite: <note>`, so `cli/upgrade.py` and the unchanged installer print it.
- `STAMP_HELD_WARNING = "version stamp held back: a step failed; the next run retries"` becomes a module constant used at the existing warning site.

### C6 — `PROJECT.md` and overview sections (`build/navigation_refresh.py`)

- New `refresh_version_line(context_dir: Path) -> bool`. It rewrites the `- **dummyIndex version:** …` line of `PROJECT.md` to the version in `meta.json`. It returns false when nothing changed or a file is missing. `_run` calls it after the stamp step when no step failed. A raise there becomes a warning.
- `_refresh_sections`: a section in `names` that the fresh output does not have is dropped. A `_Version …` preamble line is removed when the fresh preamble has none.
- Overview names become `("Stack", "Top-level layout", "Repo-root files", "Documented architecture", "How to use this file")`.

### C7 — Visible failures

- Hook (`hooks_requirements._upgrade_body`): capture `dummyindex context upgrade --if-stale` with `2>&1`. On a non-zero exit, print the constant `UPGRADE_FAILED_LINE = "dummyindex: context upgrade failed; the version stamp is held back. Run: dummyindex context upgrade"`. Then print the last 5 output lines. The hook still exits 0. The grep fast path and the `requirements sync` line stay as they are.
- `build/upgrade._STAMP_FIX_COMMAND` becomes `"dummyindex context upgrade"`.
- `skills/update/SKILL.md` step 4 matches `version stamp not advanced` and `version stamp held back`, prescribes `dummyindex context upgrade`, and explains `needs rewrite:` lines.

### C8 — One source for the `linguist-generated` list

New `build/upgrade.linguist_generated_paths() -> tuple[str, ...]`: the first token of each `_MANAGED_GITATTRIBUTES_RULES` rule. `generate_how_to_use_md()` renders the list in the "What gets committed" paragraph from it. Use a function-local import: a top-level `build` import from `output/instructions.py` gives a circular import.

## Acceptance

- [ ] Take a curated tmp repo with an old `HOW_TO_USE.md` and an old `features/HOW_TO_NAVIGATE.md`. It also has an old unedited `playbooks/add-feature.md` and no ledger. There, `refresh_deterministic_artifacts` makes all three equal their generators and writes `playbooks/ownership.json` (`tests/context/build/test_update_path_refresh.py`).
- [ ] An edited playbook with a ledger entry whose `template` differs is kept byte for byte and is named in `RefreshResult.needs_rewrite`. A second run does not name it again (`tests/context/output/test_update_path_templates.py`).
- [ ] Run `rebuild_changed(root, dummyindex_version="9.9.9")` on a curated repo stamped `0.1.0` with no source edit. It does not skip and keeps the stamp at `0.1.0`. It returns `stamp_held=True` and rewrites `HOW_TO_USE.md` (`tests/context/build/test_update_path_incremental.py`).
- [ ] After a refresh whose graph step raised, `map/files.json` keeps its prior bytes and the next `rebuild_changed` does not skip (`tests/context/build/test_update_path_incremental.py`).
- [ ] `upgrade_project` with an injected migration list applies only the in-range migrations. It holds the stamp when one raises. It reports migration notes in `needs_rewrite` and `warnings` (`tests/context/build/test_update_path_upgrade.py`).
- [ ] After a clean `upgrade_project` from `0.30.0` to `0.40.0`, `PROJECT.md` reads `- **dummyIndex version:** 0.40.0` (`tests/context/build/test_update_path_upgrade.py`).
- [ ] The upgrade hook run with a failing fake CLI exits 0 and prints `UPGRADE_FAILED_LINE` and the CLI's stderr line (`tests/context/test_update_path_hook.py`).
- [ ] `generate_how_to_use_md()` names every path from `linguist_generated_paths()` (`tests/context/output/test_update_path_templates.py`).
- [ ] The update skill text contains `version stamp not advanced`, `version stamp held back` and `dummyindex context upgrade` (`tests/context/build/test_update_path_skill_text.py`).
- [ ] Every new test file and every touched existing test module passes, and `ruff check` is clean on every touched source file.

## Risks

- Legacy repos (no `playbooks/ownership.json`) get every playbook overwritten once, hand edits and restyle output included. Git keeps the old text. In this repo that replaces the hand-authored `playbooks/gc-context.md` on the first upgrade run.
- Restyle (`domains/restyle/run.py` `_CURATED_GLOBS` has `playbooks/*.md`) edits playbooks. After the ledger exists, a restyled playbook counts as edited. It keeps its text and is reported once per template change. It does not take a new template.
- The SessionStart fast path compares `meta.json` with the CLI version baked into the hook at install time. A CLI upgraded without `dummyindex install` keeps the old baked version, so the hook can skip `upgrade --if-stale`. Not changed here.
- Concurrent `rebuild --changed` runs can race on `playbooks/ownership.json` (atomic replace, last writer wins). A lost entry falls back to the legacy rule. The W0 `.context` lock can wrap this later.
- While a stamp is stale, every `rebuild --changed` does a full deterministic refresh (no quick exit) until `dummyindex context upgrade` succeeds. `check --auto-refresh` (`cli/check.py:154`) runs `rebuild --changed`, so it pays the same cost.
- Lane E: the style ratchet scopes `.context/playbooks/*.md` (`domains/docbudget/ratchet.py:51`). A template overwrite can change a playbook's recorded style count, so `check --style` can report a rise after an upgrade.

<!-- dummyindex:consistency:begin -->
## Consistency

**Related features:**

- `equip`
- `equip`

**Conventions to honor:**

- `conventions/coding-practices.md`
- `conventions/data-access.md`
- `conventions/folder-organization.md`
- `conventions/naming.md`
- `conventions/testing.md`

<!-- dummyindex:consistency:end -->
