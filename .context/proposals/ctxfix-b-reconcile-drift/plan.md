# Plan — Lane B: per-feature committed doc basis, proof-based reconcile stamp, content-based drift

Read `spec.md` first. Paths are from the repo root. Code paths below are under `dummyindex/context/` unless the path starts with `dummyindex/skills/` or `tests/`.

Rules for every task:

- TDD: write the new test file first, run it, and see it fail. Then change the code. Then run the check.
- Run commands from the repo root with `.venv/Scripts/python`. Never run `reconcile-stamp`, `reconcile` or any `.context/` write against this repo. Tests use `tmp_path` repos only.
- An existing test named in "Update" asserts old behavior on purpose. Change it to the new expectation that is given. Do not revert the code to make the old test pass.
- Keep code comments short (why, not what). Docs and skill text use ASD-STE100.
- W0 dependency: `context_write_lock(context_dir)` is a non-reentrant context manager in `dummyindex/context/shared/atomic_io.py`. Confirm with `grep -n "def context_write_lock" dummyindex/context/shared/atomic_io.py`. Functions in `domains/drift_acks.py` and `build/doc_basis.py` never take the lock. Only the top-level operations take it: `verify_feature`, `stamp_reconciled`, and the `drift-ack` CLI record and clear paths. Taking it twice in one call stack blocks for 30 s and then raises `TimeoutError`.

  W0 contract: `write_meta`, `write_manifest`, `write_text_atomic` and the features `_write_json`/`_write_text` never take the lock. Lane D placement ops take it, so never call them inside a locked section.

Test helpers to copy (do not import across test files): `_git`, `_write_json`, `_seed_index`, `_committed_repo`, `_anchor` from `tests/context/build/test_reconcile.py:27-66`, `:358-373`.

## Tasks

### 1. New module `build/doc_basis.py` — Wave 1

Files: `dummyindex/context/build/doc_basis.py` (new), `tests/context/build/test_doc_basis.py` (new).

Reuse: move `blob_sha` from `build/reconcile.py:331-339` into this module without a change. Copy the tuple `_FEATURE_DOC_NAMES` from `drift.py:31-41` as `FEATURE_DOC_NAMES`. Use `write_text_atomic` from `dummyindex/context/shared/atomic_io.py`. Use the module docstring style of `build/reconcile.py:1-9` (one comment line, then a short docstring).

Write the API of `spec.md` → Contracts → `doc_basis.py`:

- `read_basis` returns `None` in these cases. `basis_version != 2`, or `feature_id` is not a non-empty str. `files` or `docs` is not a dict of str→str. `verified_commit` is not a str or `None`. The JSON is bad, or the read raises `OSError`.
- `write_basis` writes keys `basis_version`, `feature_id`, `verified_commit`, `docs`, `files` with `sort_keys=True`, `indent=2`, and a final newline.
- `snapshot_files(root, rels)`: for each rel, `fp = (root / rel).resolve()`. Skip it when `fp.relative_to(root.resolve())` raises `ValueError` or `fp.read_bytes()` raises `OSError`. Return the dict sorted by key.
- `drifted_paths(basis, current, acked=None)`: `acked` is a `Callable[[str], bool] | None`.
- `snapshot_docs(feature_dir)`: the `FEATURE_DOC_NAMES` files that exist, plus each `flows/*.md` file with the key `flows/<name>.md`. A change to a flow doc then counts as a doc change.

Tests in `tests/context/build/test_doc_basis.py` (`@pytest.mark.unit`):

- `basis_sha(b"a\r\nb\r\n") == basis_sha(b"a\nb\n") == blob_sha(b"a\nb\n")`.
- Round trip: `write_basis` then `read_basis` gives an equal `FeatureBasis`. The file text ends with `"\n"` and has sorted keys.
- `read_basis` returns `None` for: a missing file, `"{"`, `[]`, `basis_version` 1, `files` as a list.
- `snapshot_files` skips a missing file and a path outside root (`"../x.py"`).
- `snapshot_docs` lists only `spec.md` and `plan.md` when only those exist. With `flows/login.md` added, it also lists `flows/login.md`.
- `drifted_paths`: an equal hash gives `()`. A changed hash, an added path and a removed path each appear. An `acked` that returns true for the changed path removes it.
- CRLF case: write `auth.py` with `b"x = 1\n"`, snapshot it into a basis, rewrite it with `b"x = 1\r\n"`, and `drifted_paths(basis, snapshot_files(...)) == ()`.

Check: `.venv/Scripts/python -m pytest tests/context/build/test_doc_basis.py -q`

### 2. Committed ack store — Wave 1

Files: `dummyindex/context/domains/drift_acks.py`, `tests/context/domains/test_drift_acks_committed.py` (new).

Changes:

- `ACKS_REL = Path("drift-acks.json")` (committed). Add `LEGACY_ACKS_REL = Path("cache") / "drift-acks.json"`.
- Move the parse body of `read_acks` (`:37-49`) into `_load(path) -> list[dict]`. `read_acks` returns `_load(new path)` when the new file exists, else `_load(legacy path)`.
- `append_ack` and `clear_acks` keep their logic. They read through `read_acks`, so the first write copies the legacy entries into the new file. `_write` writes to `acks_path(context_dir)` (the new path).
- Add `drop_feature_acks(context_dir, feature_id) -> int`. It removes the entries whose `feature_id` is equal, writes only when it removed one or more, and returns the count.
- Change the module docstring. The store is committed at `.context/drift-acks.json`. The legacy cache file is read only when the new file is absent. No function here takes the write lock.

Tests (`@pytest.mark.unit`): `append_ack` writes `.context/drift-acks.json` and not `cache/`. A legacy-only store is read. After one `append_ack`, the new file holds legacy + new entries in order. `clear_acks` with only a legacy file returns its count, and then `read_acks` is `[]`. `drop_feature_acks` removes only the named feature and returns 0 with no write when nothing matches. The file mtime does not change.

Update: run `tests/context/domains/test_drift_acks.py`. If a test reads `cache/drift-acks.json` directly, change that path to `.context/drift-acks.json`.

Check: `.venv/Scripts/python -m pytest tests/context/domains/test_drift_acks_committed.py tests/context/domains/test_drift_acks.py -q`

### 3. Gate text — Wave 1

Files: `dummyindex/context/reconcile_gate.py`, `tests/context/test_reconcile_gate_wording.py` (new).

Changes (text only, no logic):

- `render_block` (`:82-93`): replace the first part with the text below. Keep the JSON shape.

  ```text
  dummyindex reconcile gate: `.context/` is stale after a substantial session. Before this session ends, reconcile the drifted parts so the index stays a reliable answer to "how does this code work?". For each drifted feature, update its docs (`/dummyindex --recouncil <feature>`), then run `dummyindex context reconcile-stamp --feature <feature>`. If that command refuses because the docs did not change, and the source change needs no doc update, run `dummyindex context drift-ack --feature <feature> --reason "<why>"`. Then run `dummyindex context reconcile-stamp`. It advances the anchor only when no feature is drifted, and it lists the work that remains. Commit the refreshed index as its own commit (`git add .context && git commit -m "docs(context): reconcile"`). Do NOT skip silently — this is the per-session reconcile gate.
  ```
- `render_block` features part (`:95-99`): "For each drifted feature, re-run its council enrichment (`/dummyindex --recouncil <feature>`) and then `reconcile-stamp --feature <feature>`. Drifted features: …".
- `render_multi_block` (`:160-173`) and `render_advisory_block` (`:186-196`): remove each `If you already reconciled … just run … reconcile-stamp … don't redo the work.` sentence. Put this text in its place:

  ```text
  Verify each updated feature with `reconcile-stamp --feature <id>` (if it refuses with unchanged docs and no doc update is needed, use `drift-ack`); a bare `reconcile-stamp` then advances the anchor.
  ```
- Module docstring (`:1-8`): the gate tells the agent to verify each feature, then stamp. It never stamps.

Tests (`@pytest.mark.unit`, build `DriftReport(rows=(), drifted_features=("auth",))` from `dummyindex.context.drift`). Cover `render_block`, `render_multi_block(((tmp_path, report),), base=tmp_path)` and `render_advisory_block(...)`. For each one, `json.loads(out)["reason"]` contains `reconcile-stamp --feature` and `drift-ack`, and does not contain `just run`.

Check: `.venv/Scripts/python -m pytest tests/context/test_reconcile_gate_wording.py tests/context/test_reconcile_gate.py -q`

### 4. Reconcile report: content drift, records, unowned scan — Wave 2

Files: `dummyindex/context/build/reconcile.py`, `tests/context/build/test_reconcile_orphan_content.py` (new).

Changes:

- Import from `.doc_basis`: `blob_sha`, `basis_sha`, `read_basis`, `snapshot_files`, `drifted_paths`. Delete the local `blob_sha` definition. `from dummyindex.context.build.reconcile import blob_sha` must still work (`cli/drift_ack.py:83`, `tests/context/cli/test_plan_update_json.py:101`). Import `read_acks` from `dummyindex.context.domains.drift_acks`.
- Add `AnchorStatus.CONTENT = "content"` with a docstring line. The line says that the anchor commit is not in this clone. But every feature has a basis, so drift comes from content.
- Add field `unreadable_feature_records: tuple[str, ...] = ()` to `ReconcileReport`, and add it to `has_drift`.
- Add a frozen dataclass `_FeatureRecords(owners, dirs, files, unreadable)` and `_feature_records(context_dir)`. Use the same loop as `_file_owners` (`:400-424`). `dirs` maps feature id → folder. `files` maps feature id → tuple of owned paths. `unreadable` holds `feature_json.relative_to(context_dir).as_posix()` for each file that raises `OSError` or `json.JSONDecodeError`, or whose payload is not a dict. `_file_owners` returns `_feature_records(context_dir).owners` (same signature).
- Add `_is_acked(acks, feature_id, root, rel) -> bool`: read the bytes of `root / rel` (`False` on `OSError`). Return true when an entry has `feature_id` equal, `path` in `(None, rel)`, and `acked_sha` in `(basis_sha(data), blob_sha(data), hashlib.sha256(data).hexdigest())`.
- Add `_content_drift(records, root, acks) -> tuple[set[str], set[str]]` that returns `(drifted, based)`. For each `fid, fdir` in `records.dirs`: `basis = read_basis(fdir)`. Skip when it is `None`. Add the id to `based`. Add it to `drifted` when `drifted_paths(basis, snapshot_files(root, records.files.get(fid, ())), acked=lambda rel: _is_acked(acks, fid, root, rel))` is not empty.
- Add `_indexed_code_paths(context_dir, root) -> set[str]`: the `path` values of `map/files.json` (`{"files": [{"path": ...}]}`) where `(root / path).is_file()`. Return an empty set on `OSError`, bad JSON or a wrong shape.
- Rewrite the body of `compute_reconcile_report` in this order. Keep `in_scope`, `_hidden` and the anchor-status logic as they are.
  1. `records = _feature_records(context_dir)`, `owners = records.owners`, `acks = read_acks(context_dir)`, `content_drifted, based = _content_drift(records, resolved_root, acks)`.
  2. `removed = tuple(sorted(p for p in owners if in_scope(p) and not (resolved_root / p).is_file()))`.
  3. No anchor: return `awaiting`, `drifted_features=tuple(sorted(content_drifted))`, `unreadable_feature_records=records.unreadable`, status `NONE`. Leave `removed_files` and `unassigned_new_files` empty, as today.
  4. `commit_exists(...) is False`: keep the `detect()` loop (`:126-135`) and the unassigned value. Set `unbased = {fid for path, ids in owners.items() if in_scope(path) for fid in ids if fid not in based}`. Set status `CONTENT` when `unbased` is empty, else `MISSING_FROM_REPO`. Set `drifted_features = sorted(content_drifted | unbased)`, `removed_files = removed`, and the unreadable records.
  5. `delta is None`: return status `NONE`, `drifted_features=tuple(sorted(content_drifted))`, the unreadable records, and `awaiting`.
  6. Anchored: `git_drifted = {fid for path in (*delta.modified, *delta.removed) if not _hidden(path) for fid in owners.get(path, ()) if fid not in based}`. Set `unassigned = tuple(sorted(p for p in set(delta.added) | _indexed_code_paths(context_dir, resolved_root) if p not in owners and not _hidden(p)))`. Return `drifted_features=tuple(sorted(git_drifted | content_drifted))`, `removed_files=removed`, `unassigned_new_files=unassigned`, and the unreadable records.
- Change the docstrings of the module, `AnchorStatus`, `ReconcileReport` and `compute_reconcile_report` to these rules.

Tests in `tests/context/build/test_reconcile_orphan_content.py` (`@pytest.mark.unit`). Use a repo with features `auth` (`auth.py`) and `db` (`db.py`). Write a basis with `write_basis(fdir, FeatureBasis(fid, snapshot_files(root, [file]), snapshot_docs(fdir)))`.

- An orphaned anchor (`"0" * 40`) with a basis for both and `auth.py` changed after the basis: `anchor_status == AnchorStatus.CONTENT`, `anchor_broken is False`, `drifted_features == ("auth",)`.
- An orphaned anchor with a basis only for `db`: status `MISSING_FROM_REPO`, and `drifted_features == ("auth",)`.
- Take an anchored repo where `auth` has a basis. `auth.py` changed and was committed, and then the basis was rewritten to the new content. `auth` is not in `drifted_features`.
- A committed modification of `extra.py`, owned by no feature and listed in a hand-written `.context/map/files.json` (`{"schema_version": 1, "files": [{"path": "extra.py"}]}`): `"extra.py" in unassigned_new_files`.
- A corrupt `features/db/feature.json` (`"{"`): `"features/db/feature.json" in report.unreadable_feature_records` and `report.has_drift`.
- An owned file deleted and an unowned tracked file deleted: `removed_files` lists only the owned one.
- An ack: `append_ack(context_dir, feature_id="auth", path="auth.py", acked_sha=basis_sha(new_bytes))` clears `auth` from `drifted_features`.

Update in `tests/context/build/test_reconcile.py`: none in this task. Run the file. A failure in a test about `removed_files` or `unassigned_new_files` is expected only where the test relied on unowned removed paths. Change that assertion to the owned-only rule and name the test in the commit message.

Check: `.venv/Scripts/python -m pytest tests/context/build/test_reconcile_orphan_content.py tests/context/build/test_reconcile.py tests/context/build/test_index_repair.py -q`

### 5. Verify and stamp — Wave 3

Files: `dummyindex/context/build/reconcile.py`, `tests/context/build/test_reconcile_per_feature_basis.py` (new), `tests/context/build/test_reconcile.py` (update).

Changes:

- Import `context_write_lock` from `dummyindex.context.shared.atomic_io`, `drop_feature_acks` from `domains.drift_acks`, and `FeatureBasis`, `write_basis`, `snapshot_docs` from `.doc_basis`.
- Add `class VerifyStatus(str, Enum)` with the six values from `spec.md`, and a frozen dataclass `VerifyResult(feature_id, status, drifted_paths: tuple[str, ...] = (), error: str | None = None)`.
- Add `verify_feature(context_dir, root, feature_id) -> VerifyResult`. Run all of it inside `with context_write_lock(context_dir):`.
  1. `records = _feature_records(context_dir)`. Return `UNKNOWN_FEATURE` when `feature_id` is not in `records.dirs`.
  2. Return `AWAITING_ENRICHMENT` when `(fdir / PENDING_ENRICHMENT_MARKER).exists()`.
  3. `current = snapshot_files(root, records.files.get(feature_id, ()))`, `docs = snapshot_docs(fdir)`, `old = read_basis(fdir)`.
  4. When `old` is not `None` and `docs == old.docs`: `paths = drifted_paths(old, current, acked=...)` with `_is_acked` and `read_acks(context_dir)`. Return `ALREADY_CLEAN` (no write) when `paths` is empty. Else return `DOCS_UNCHANGED` with `drifted_paths=paths`. When the docs changed, always go to step 5. An old doc edit must not count as proof for a later source change.
  5. In `try`: `write_basis(fdir, FeatureBasis(feature_id, current, docs, head_commit(root)))`, then `drop_feature_acks(context_dir, feature_id)`. On `OSError as exc`, return `WRITE_FAILED` with `error=str(exc)`.
  6. Return `VERIFIED`.
- `StampResult`: add `write_error: str | None = None`. Update its docstring.
- `stamp_reconciled`: move the current body into `_stamp_locked(context_dir, root, *, force, to_commit)`. `stamp_reconciled` resolves `root` and runs `with context_write_lock(context_dir): return _stamp_locked(...)`. In `_stamp_locked`:
  - `blocked = bool(report.unassigned_new_files or report.awaiting_enrichment or report.unreadable_feature_records)`.
  - `drift_blocked = bool(report.drifted_features) and to_commit is None`.
  - Keep the `anchor_broken` refusal. Refuse when `(blocked or drift_blocked) and not force`.
  - The stamp never writes a basis. Only `verify_feature` writes one. Reason: in this repo 3 features (`freshness-statusline`, `lesson`, `observe`) have drift rows but no commit drift. So a stamp-time basis would hide them.
  - In one `try` block, call `_write_stamp_manifest(context_dir, root)` first and `write_meta(...)` LAST. Move the current manifest code `:300-307` into the first helper with no `try`. `except OSError as exc: return StampResult(report=report, write_error=f"{type(exc).__name__}: {exc}")`.
  - Delete `_write_doc_basis` and `_feature_file_shas`. Keep the constants `DOC_BASIS_REL` and `DOC_BASIS_VERSION` (drift.py still reads the legacy file). Change their comment: legacy, read-only, never written.
  - Change the `stamp_reconciled` docstring. It names these: drift blocks a bare stamp, the write order (manifest, then meta), and the lock. It also says that the stamp never writes a basis.

Tests in `tests/context/build/test_reconcile_per_feature_basis.py` (`@pytest.mark.unit`). Use the two-feature repo of task 4, anchored at HEAD, with `spec.md` in each feature folder.

- Edit `auth.py` and `db.py` and commit. A bare `stamp_reconciled` refuses, `meta.json` bytes are unchanged, and both ids are in `drifted_features`.
- `verify_feature(..., "auth").status == VerifyStatus.VERIFIED`. `features/auth/basis.json` has `basis_version` 2. `compute_reconcile_report(...).drifted_features == ("db",)`.
- Edit `auth.py` again. A verify with an unchanged `spec.md` returns `DOCS_UNCHANGED` with `"auth.py"` in `drifted_paths`. After `append_ack(... acked_sha=basis_sha(...))`, `auth` is not drifted, and a verify returns `ALREADY_CLEAN`.
- After you change `features/auth/spec.md`, the verify returns `VERIFIED`, and `read_acks` has no `auth` entry.
- Docs changed while the feature is clean: the verify returns `VERIFIED`, and `read_basis(...).docs` holds the new `spec.md` hash.
- `verify_feature(..., "nope")` returns `UNKNOWN_FEATURE`. A `.pending-enrichment` marker gives `AWAITING_ENRICHMENT`.
- After both features are verified, a bare stamp advances to HEAD.
- No basis write in the stamp: a clean repo with no basis, anchored at HEAD. The bare stamp advances, and no `basis.json` exists.
- Take a feature with no basis that git reports as drifted (committed edit of `auth.py`, no doc change). `verify_feature` returns `VERIFIED`, and `auth` leaves `drifted_features`.
- Write failure: `monkeypatch.setattr(reconcile, "write_manifest", raising OSError)` on a clean repo. The result has `write_error` set, `stamped_commit is None`, and `meta.json` keeps the old anchor.

Update in `tests/context/build/test_reconcile.py` (expectations are fixed. Do not change the code to satisfy the old ones):

- `test_stamp_advances_anchor_when_clean`: before `stamp_reconciled`, call `verify_feature(context_dir, root, "auth")` and assert `VERIFIED`. The rest stays.
- `test_stamp_does_not_block_on_drift_only`: rename it `test_stamp_refuses_on_drift_only`. Assert `result.refused is True`, `result.stamped_commit is None`, `_anchor(context_dir) == head`, and `"auth" in result.report.drifted_features`. Remove the `dirty_source` assertion.
- `test_stamp_writes_doc_basis_with_blob_shas`: rename it `test_verify_writes_lf_normalized_basis`. Keep the `newline` parameter. Commit `auth.py` with `"def login(): return True" + newline`, seed the anchor at the new HEAD, call `verify_feature(context_dir, root, "auth")`, and read `features/auth/basis.json`. Assert `basis_version == 2` and `files["auth.py"] == hashlib.sha1(b"blob %d\x00" % len(lf) + lf).hexdigest()` where `lf = b"def login(): return True\n"`.
- `test_refused_stamp_does_not_touch_doc_basis`: the path is `.context/features/auth/basis.json`. It does not exist after the refused stamp. It also does not exist after the forced stamp (the stamp never writes a basis). Delete the stale-payload setup.
- `test_off_git_stamp_writes_no_doc_basis`: the path is `.context/features/auth/basis.json`.
- Delete `_basis_payload` if no test uses it.

Check: `.venv/Scripts/python -m pytest tests/context/build/test_reconcile_per_feature_basis.py tests/context/build/test_reconcile_orphan_content.py tests/context/build/test_reconcile.py tests/context/build/test_index_repair.py -q`

### 6. Drift scanner — Wave 4

Files: `dummyindex/context/drift.py`, `tests/context/test_drift_basis_v2.py` (new), `tests/context/test_drift.py` (update).

Changes:

- Import `FEATURE_DOC_NAMES`, `CORE_DOC_NAMES`, `basis_sha`, `read_basis` from `dummyindex.context.build.doc_basis`, and `_feature_records` from `dummyindex.context.build.reconcile`. Delete `_FEATURE_DOC_NAMES`, `_build_file_feature_map` and `_iter_feature_files`.
- `DriftReport`: add `unreadable_feature_records: tuple[str, ...] = ()`. Add it to `has_drift`. In `compute_badge`, add `len(report.unreadable_feature_records)` to `anchored`. Pass `reconcile.unreadable_feature_records` in both `DriftReport(...)` returns of `compute_drift`.
- `compute_drift`: build `file_to_features` from `records.owners`, and `v2 = {fid: b.files for fid, d in records.dirs.items() if (b := read_basis(d)) is not None}`. For each `(rel, feature_id)`:
  - `feature_id in v2`: compare `basis_sha(bytes)` (cache it per rel) with `v2[feature_id].get(rel)`. Equal → suppressed. Else → row.
  - Else, when `rel in doc_basis.get(feature_id, {})` (legacy v1 cache): today's `blob_sha` compare.
  - Else: today's fallback (manifest, then mtime).
  - Unreadable bytes: today's rule (mtime fallback for every owner).
- Rename `_newest_doc_mtime` to `_docs_fresh_mtime`. It uses the existing `CORE_DOC_NAMES` files. When none exists, it uses the existing other `FEATURE_DOC_NAMES` files. It returns the MIN mtime, or `0.0` when no doc exists.
- `_ack_shas`: return `(basis_sha(data), blob_sha(data), hashlib.sha256(data).hexdigest())`.
- Add `_render_unreadable_section(paths)`: heading `### Unreadable feature records`, then "N feature record(s) cannot be read. Their files are not checked for drift. Fix or regenerate each `feature.json`:", then one `- \`path\`` line for each path. Call it in `render_drift_summary`.
- Text: the footer (`:314-317`) becomes "_To clear a feature, update its docs, then run `dummyindex context reconcile-stamp --feature <id>`. If that command refuses because the docs did not change and no doc update is needed, run `dummyindex context drift-ack --feature <id> --reason \"<why>\"`._".
- Text: in the commit-anchored footer (`:249-257`), replace the old words. Old: "then `reconcile-stamp` the anchor". New: "run `reconcile-stamp --feature <id>` for each updated feature, then `reconcile-stamp` to advance the anchor".
- Text: the `_render_drifted_features_section` sentence changes. Old: "this signal clears only on `reconcile-stamp`". New: "this signal clears when you run `reconcile-stamp --feature <id>` after you update its docs".
- Rewrite the module docstring (`:1-8`) to match.

Tests in `tests/context/test_drift_basis_v2.py` (`@pytest.mark.integration`, and copy `_touch`, `_make_feature` from `tests/context/test_drift.py`):

- A v2 basis that matches gives no row even when the source mtime is newer than every doc.
- A v2 basis that differs gives a row. After `verify_feature` (with a git repo, or with no anchor), the row is gone.
- A file that a feature owns but its v2 basis does not list gives a row.
- No basis, docs `spec.md`@200, `plan.md`@1000, `concerns.md`@1000, source@500: one row. After `spec.md`@1000: no row.
- No basis and only `architecture.md`@1000, source@500: no row (legacy fallback).
- A corrupt `feature.json`: `report.unreadable_feature_records` is set, `has_drift` is true, `render_drift_summary` contains `### Unreadable feature records`, and `compute_badge` is not `"[ctx ✓]"`.
- `render_drift_summary` of a report with one row contains `reconcile-stamp --feature` and `drift-ack`, and does not contain `Drift clears naturally`.

Update in `tests/context/test_drift.py`:

- `test_any_feature_doc_suppresses_drift`: rename it `test_one_fresh_legacy_doc_does_not_suppress_drift` and assert `report.has_drift`.
- `test_v014_spec_or_plan_suppresses_drift`: rename it `test_one_fresh_core_doc_does_not_suppress_drift`, assert `report.has_drift`, then touch `spec.md` to 1000.0 and assert `not compute_drift(tmp_path).has_drift`.
- `test_mtime_row_survives_changed_rebuild_and_clears_on_stamp`: before `stamp_reconciled`, call `verify_feature(tmp_path / ".context", tmp_path, "service-loop")` and assert `VERIFIED`. The stamp still asserts `refused is False` and `stamped_commit == head`. The final `rows == ()` stays.

Check: `.venv/Scripts/python -m pytest tests/context/test_drift_basis_v2.py tests/context/test_drift.py tests/context/cli/test_plan_update_json.py tests/context/cli/test_plan_update_badge.py tests/context/test_reconcile_gate.py tests/context/test_reconcile_scope.py -q`

### 7. CLI surfaces — Wave 4

Files: `dummyindex/context/cli/reconcile.py`, `dummyindex/context/cli/maintain.py`, `dummyindex/context/cli/drift_ack.py`, `dummyindex/context/cli/help.py`, `tests/context/cli/test_reconcile_stamp_feature_cli.py` (new), `tests/context/cli/test_maintain.py` (update).

Changes:

- `cli/reconcile.py` `run_stamp`: take `--feature` with `parse_kv_flags(rest, allowed={"--feature"})` (already imported, `:16`) after the `--force`/`--heal-orphaned`/`--to` pulls. When `--feature` is given with `force`, `heal_orphaned` or `to_commit`, print `error: --feature cannot be combined with --force, --to or --heal-orphaned` to stderr and return 2. With `--feature`, call `verify_feature` and return `_render_verify(result)` (exit codes from `spec.md`). The messages:
  - verified: stdout `context reconcile-stamp: feature <id> verified (basis recorded). Run \`dummyindex context reconcile-stamp\` to advance the anchor when no feature is drifted.`
  - already_clean: stdout `context reconcile-stamp: feature <id> already matches its basis; nothing to verify.`
  - unknown_feature: stderr `error: unknown feature '<id>'`
  - awaiting_enrichment: stderr `context reconcile-stamp: REFUSED — feature <id> awaits enrichment. Enrich it, run \`dummyindex context mark-enriched --feature <id>\`, then retry.`
  - docs_unchanged: stderr `context reconcile-stamp: REFUSED — the docs of feature <id> did not change since its last verification, but these files changed: <comma list>. Update its docs (\`/dummyindex --recouncil <id>\`), or, if no doc update is needed, run \`dummyindex context drift-ack --feature <id> --reason "<why>"\`.`
  - write_failed: stderr `error: basis write failed: <error>`
- `run_stamp`: wrap each `stamp_reconciled` and `verify_feature` call with `except TimeoutError as exc:` → stderr `error: <exc>`, return 1. After the refusal checks, when `result.write_error`: stderr `error: stamp write failed (<write_error>); the anchor did not move.`, return 1.
- `_render_stamp_refusal`: in the orphan text, change the words. Old: "(history was rewritten by a rebase/squash, or it was never fetched)". New: "(history was rewritten by a rebase/squash, this is a shallow clone, or it was never fetched)". After `_print_blockers`, when `report.drifted_features`, print `  drifted features:     <list>` and `  → verify each: update its docs, then \`dummyindex context reconcile-stamp --feature <id>\` (if it refuses with unchanged docs and no doc update is needed, \`drift-ack\`).`. When `report.unreadable_feature_records`, print `  unreadable feature records: <list>` and `  → fix or regenerate each feature.json.`. All of these go to stderr.
- `_print_report`: when `report.anchor_status == AnchorStatus.CONTENT`, print `  NOTE: anchor <sha12> is not in this clone (rewritten history or shallow clone); drift comes from each feature's committed basis.` and continue (no return). Print `  WARNING: unreadable feature records: <list>` when present. Replace the final remedy line with: `  For each drifted feature: update its docs (\`/dummyindex --recouncil <feature-id>\` on Claude, \`$dummyindex --recouncil <feature-id>\` on Codex), then \`dummyindex context reconcile-stamp --feature <feature-id>\`. Then \`dummyindex context reconcile-stamp\` advances the anchor.`
- `_report_to_dict`: add `"unreadable_feature_records": list(report.unreadable_feature_records)`.
- Module docstring (`:1-8`): add the per-feature verify and the drift block.
- `cli/maintain.py` `_maintain_stamp` (`:331-380`): remove `to` from `value_keys` and `force`, `heal-orphaned` from `bool_keys`. When `_parse_flags` reports one of them, the existing usage error applies. Set `stamp_args = ["--root", str(context_dir.parent), "--feature", feature_id]`. Change the docstring and the module docstring line 6: `stamp` runs `reconcile-stamp --feature` and ticks the feature's units only on success.
- `cli/drift_ack.py` `_record`: on git, use `basis_sha(data)` (import from `dummyindex.context.build.doc_basis`). Off git, keep sha256. Wrap the record loop and the `clear_acks` call in `with context_write_lock(context_dir):`, with `TimeoutError` → stderr + return 1. The flavor text on git is `content sha (git blob, LF-normalized)`.
- `cli/help.py`: in the `reconcile-stamp` entry (`:201-214`), add `[--feature ID]` and describe it. It is a per-feature verify. A bare stamp refuses while any feature is drifted. In the `drift-ack` entry (`:767-780`), change "gitignored cache/drift-acks.json" to "committed .context/drift-acks.json" and "for this machine/workflow" to "for this repo". In the `maintain` `stamp` lines (`:603-605`), say that it runs `reconcile-stamp --feature ID` and that `--force`/`--to`/`--heal-orphaned` are not accepted.

Tests in `tests/context/cli/test_reconcile_stamp_feature_cli.py` (`@pytest.mark.unit`, `dispatch` from `dummyindex.context.cli`, `capsys`):

- `dispatch(["reconcile-stamp", str(root), "--feature", "auth", "--force"])` returns 2.
- A verify of a drifted `auth` returns 0, the stdout has `verified`, and `features/auth/basis.json` exists.
- An unknown feature returns 2.
- Docs unchanged after a basis returns 1, and the stderr has `drift-ack`.
- A bare stamp with a drifted feature returns 1, and the stderr has `reconcile-stamp --feature`.
- A write failure (monkeypatch `dummyindex.context.build.reconcile.write_manifest` to raise `OSError`) returns 1, and the stderr has `the anchor did not move`.
- `reconcile --json` has the key `unreadable_feature_records`.
- `dispatch(["maintain", "stamp", "--feature", "auth", "--force", "--root", str(root)])` returns 2.

Update in `tests/context/cli/test_maintain.py`: `test_stamp_wraps_reconcile_stamp_and_ticks_units` keeps `rc == 0` and `"ticked" in out`. Replace the anchor assertion with: `meta["indexed_commit"]` equals the anchor that the fixture wrote, and `(drifted_repo / ".context" / "features" / "auth" / "basis.json").is_file()`. The unit-status assertions stay.

Check: `.venv/Scripts/python -m pytest tests/context/cli/test_reconcile_stamp_feature_cli.py tests/context/cli/test_maintain.py tests/context/build/test_reconcile.py -q`

### 8. Skill text — Wave 5

Files: `dummyindex/skills/council/65-reconcile.md`, `dummyindex/skills/skill.md`.

Changes (ASD-STE100: one instruction per sentence, short sentences, active voice):

- `65-reconcile.md` "## The anchor (Model B)": only `ingest` and a bare `reconcile-stamp` move the anchor. A bare stamp moves it only when no feature is drifted.
- `65-reconcile.md` step 3: after the re-enrichment of each drifted or placed feature, run `dummyindex context reconcile-stamp --feature <id>`. A feature with no basis gets its first basis from this command, with no doc-change check. If the command refuses with unchanged docs and the source change needs no doc update, run `dummyindex context drift-ack --feature <id> --reason "<why>"`. Each verified feature has a committed `features/<dir>/basis.json`. Only the per-feature stamp writes it.
- `65-reconcile.md` step 4: delete the sentence below.

  ```text
  "The stamp deliberately does **not** block on `drifted_features` … only the stamp does."
  ```

  Write: the stamp refuses (exit 1) in four cases. The cases are a drifted feature, an unassigned file, a feature that awaits enrichment, or an unreadable `feature.json`. It names each one. A stamp write failure exits 1, and the anchor does not move. `--force` advances the anchor, but drift that a basis records stays visible.
- `65-reconcile.md`: add a short "Orphaned anchor" paragraph. When every feature has a basis, status `content` is not an error. A clean bare stamp re-anchors at HEAD. When a feature has no basis, verify it with `--feature`, or re-baseline with `--to <commit>`.
- `65-reconcile.md` `## Why it's restart-safe`: add that `basis.json` and `drift-acks.json` are committed, so a fresh clone gets the same drift.
- `skill.md` line 251 (Stop hook bullet) and line 428. Say that the gate directs the session to verify each feature with `reconcile-stamp --feature <id>`, then a bare `reconcile-stamp`. Keep the rest.

Check: `.venv/Scripts/python -m pytest tests/test_skills_doc_hygiene.py -q` (run only. Lane A owns that test file, so do not edit it). Then `grep -n "does \*\*not\*\* block on" dummyindex/skills/council/65-reconcile.md` prints nothing.

### 9. Acceptance — Wave 6

Run the full lane test command and compare the failures with `D:/temp/ctxfix/baseline-failures.txt`. Write the output to `D:/temp/ctxfix/laneB-acceptance.log`.

```bash
.venv/Scripts/python -m pytest tests/context/build tests/context/test_drift.py tests/context/test_drift_basis_v2.py tests/context/domains/test_drift_acks.py tests/context/domains/test_drift_acks_committed.py tests/context/cli/test_reconcile_stamp_feature_cli.py tests/context/cli/test_maintain.py tests/context/cli/test_plan_update_json.py tests/context/cli/test_plan_update_badge.py tests/context/cli/test_reconcile_gate_e2e.py tests/context/test_reconcile_gate.py tests/context/test_reconcile_gate_wording.py tests/context/test_reconcile_scope.py tests/context/test_hooks.py tests/context/domains/restyle/test_run.py tests/test_skills_doc_hygiene.py -q > D:/temp/ctxfix/laneB-acceptance.log 2>&1
```

Check: the last line of the log shows 0 failed, or only failures listed in `baseline-failures.txt`.

## Cross-lane needs (not in this checklist)

- Lane C, `build/enriched_refresh.py:214-234`: on an orphaned anchor, write `.pending-enrichment` only into a feature folder where `read_basis(folder) is None` (`from dummyindex.context.build.doc_basis import read_basis`). Today it marks every feature, and that undoes the content recovery.
- Lane C, `output/instructions.py`: in the HOW_TO_USE "What gets committed" table, add `features/<id>/basis.json` (committed per-feature verification basis, CLI-owned). Also add `drift-acks.json` (committed drift acknowledgements). In the reconcile text (`:28`, `:84`, `:424`, `:463`, `:497`), say: verify each feature with `reconcile-stamp --feature <id>`, then a bare `reconcile-stamp`. No `.gitignore` change.
- Lane A, `dummyindex/skills/build/SKILL.md` close-out: `maintain stamp --feature <id>` is now a per-feature verify. The loop must end with a bare `reconcile-stamp`, which refuses while any feature is drifted.
- Lane D, placement ops: move or delete `basis.json` with its feature folder. On a merge, do not copy the source basis into the target (the target must verify again). The INDEX rebuild reads only `feature.json`.
- Unowned text files (`output/bootstrap.py:113`, `output/agents_md.py:43`, `output/docs.py:121`, `dummyindex/skills/gc/SKILL.md`, `dummyindex/skills/plan/SKILL.md`): optional wording "verify each feature, then stamp". These stay correct without the change.
- Lane C note: the stamp still writes `cache/manifest.json` (now before `meta.json`). Lane C decides whether a stamp-time manifest masks doc changes from `rebuild --changed` (correctness finding, Case B).

## Critique (inline, one round)

Three lenses (reuse, risk, testability) ran inline. No subagents (lane rule).

Changed:

- (1) `verify_feature` always rewrites the basis when the docs changed, so an old doc edit cannot later pass as proof.
- (2) Dropped a test file name that does not exist from the task 4 check.

Left as is:

- The lock has no test (a held lock blocks for 30 s).
- Restyle can satisfy the "docs changed" check (the agent must still name the feature).
- `--heal-orphaned` can still hide the drift of features with no basis (explicit opt-in with a warning).

Second review (advisor) changed:

- (3) Removed the stamp-time basis bootstrap (3 features here have drift rows but no commit drift). A bootstrap would hide them.
- (4) The no-doc-change exit is "verify first, `drift-ack` only on `docs_unchanged`". This is because acks do not clear git drift of a feature with no basis.
- (5) `snapshot_docs` includes `flows/*.md`.
- (6) The task 7 check no longer runs `tests/context/test_drift.py`, which task 6 edits in the same wave.
- (7) W0 contract: writers never take the lock.
