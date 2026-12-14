# Index lifecycle — implementation

`runner.py` builds every artifact from the `pipeline/build/` structure. `incremental.py` exits early when no hash changed. A curated index goes to `enriched_refresh.py`, which writes deterministic artifacts only. A stale stamp stays for `context upgrade`. `navigation_refresh.py` keeps annotations.

`context_upgrade.py` runs the upgrade steps under `cache/upgrade.lock`. `upgrade.py` backs up and retires old paths. It deletes retired `cache/` scratch unsaved. `cli/upgrade.py` exits early on a current index.

`reconcile.py` reports drift and stamps. `doc_basis.py` hashes files and docs for `basis.json` and ignores CRLF. Tests: `test_update_path_*`, `test_first_verify_*`, `test_reconcile_*`, `test_context_upgrade.py`, `test_upgrade.py`, `test_doc_basis.py`, `test_index_repair.py`.
