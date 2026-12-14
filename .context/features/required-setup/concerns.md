## Data integrity

- **Low — `write_requirements` takes no lock.** `upsert_toml_wired` holds `context_write_lock` over its read and write, so the equip install path is safe (`dummyindex/context/domains/config.py:565-581`, `dummyindex/context/cli/equip/install.py:473-477`). `write_requirements` itself takes none (`dummyindex/context/domains/requirements/toml_io.py:430-435`). `seed_config_toml` calls it directly under the upgrade lock only (`dummyindex/context/build/context_upgrade.py:436`). A new caller that reads the file first must hold the lock across its read and write.

## Security

- **Medium — a committed file can trigger a user-scope write at session start.** The `SessionStart` hook runs `requirements sync --local-only` (`dummyindex/context/hooks_requirements.py:110-111`). Sync runs the skill-family install whenever the stamp is missing or below `min_version` (`dummyindex/context/domains/requirements/sync.py:94-109`, `dummyindex/context/domains/requirements/sync.py:178-181`). Both values come from the repo, so a high `min_version` makes each session run `dummyindex install --scope user --skill-only`. The install writes only bundled skills, so the impact is low. Skip the family install in the hook, or ask first.
- **Low — a sentinel string in project settings mutes the global hooks.** The global hook exits when `grep` finds `DUMMYINDEX_REQUIREMENTS` in project settings (`dummyindex/context/hooks_requirements.py:42-46`). The match is textual, not structural. A repo can carry the string without carrying a working hook. The gate only warns, so the impact is a missed warning and a missed upgrade. Match the hook entry, not the bare word.
- **Checked, no defect: argument injection into the installer.** Plugin and marketplace names must match `_NAME_RE`, and the repo must match `_REPO_RE`, before they reach argv (`dummyindex/context/domains/requirements/sync.py:49-51`, `dummyindex/context/domains/requirements/sync.py:213-223`). A reviewed id cannot swap its repo even with `--yes` (`dummyindex/context/domains/requirements/sync.py:224-227`). Keep both checks when the install path changes.

## Product surface

- **The upgrade hook hides sync failures.** The hook discards the output and the exit code of the sync step (`dummyindex/context/hooks_requirements.py:110-111`). A failed family install leaves no trace in the session. Gap: only the gate on the next prompt reveals the gap, and a bypass hides that too.
