## Data integrity

- `dummyindex/context/domains/equip/lifecycle/evolve.py:59-67`, `dummyindex/context/domains/equip/lifecycle/library.py:191-216`, `dummyindex/context/cli/equip/dispatch.py:624`, `dummyindex/context/cli/equip/dispatch.py:739` — the body is written before the manifest persists. A manifest-write failure leaves the body against the old baseline, and `status` reads it as user-owned. Inspect both files before retry. Exact-once patch text may be stale.
- `dummyindex/context/cli/equip/library_verbs.py:35-56` — `store_items` silently skips agents whose body file is missing. A mid-store error returns 1 and keeps earlier entries.
- `dummyindex/context/domains/equip/generate/adapters.py:117-120`, `dummyindex/context/domains/equip/generate/adapters.py:131-167` — a pointer counts as pristine when its skeleton matches. A hand-edited description is replaced on the next write.
- `dummyindex/context/domains/equip/generate/fresh.py:161` — `fresh_rendered` calls `specialist_caps_from_manifest` without `context_dir`, but apply passes it (`dummyindex/context/cli/equip/dispatch.py:358`). Refresh and reset treat a finished task-scoped specialist as live. Apply stops rendering it.

## Sourcing

- Upstream text enters the agent prompt verbatim. The overlay only frames it. `warn:url` makes auto-adoption rare (`dummyindex/context/cli/equip/source.py:327-333`, `dummyindex/context/domains/equip/plugins/sourcing.py:156`).
- `--dry-run --source` still calls GitHub and skills.sh. Read-only means no writes, not offline (`dummyindex/context/cli/equip/source.py:274-357`).
- Sourced items carry only two overlay invariants. Template invariants drop, so the alarm covers less (`dummyindex/context/domains/equip/generate/sourced.py:18-21`, `dummyindex/context/domains/equip/generate/sourced.py:101`).
- An upstream change is report-only. The pin holds until `equip reset` (`dummyindex/context/cli/equip/source.py:253-271`).

## Security

- `dummyindex/context/cli/equip/dispatch.py:549-560`, `dummyindex/context/cli/equip/dispatch.py:714-735`, `dummyindex/context/domains/equip/generate/adapters.py:131-167` — regeneration and migration must not turn a sentinel or an old path baseline into foreign-destination ownership. Merge checks the canonical destination independently, rejects linked targets and keeps edited pointers.
- `dummyindex/context/domains/equip/lifecycle/library.py:219-233` — `reverify` hashes every `grounding` path in `library.json` without containment. A forged index can test any readable file against a hash.
- `dummyindex/context/domains/equip/lifecycle/status.py:285`, `dummyindex/context/domains/equip/lifecycle/status.py:328` — `refresh` and `reset` write `root / item.path` from the registry. A forged generated record can carry an absolute or parent path. `contained_path` guards only sidecars (`dummyindex/context/domains/equip/generate/grounding.py:58-71`).

## Product surface

- **Deleting a generated specialist to decline it** — refresh reports a missing body without recreating it. Apply regenerates the baseline specialists and any signalled one. Deletion is no durable opt-out (`dummyindex/context/domains/equip/generate/catalog.py:136-160`, `dummyindex/context/domains/equip/lifecycle/status.py:239-242`).
- **A later preparation write fails** — legacy migrations restore only on later required-write failures. Canonical files, settings and registry may already exist. Inspect the registry and warnings before retry (`dummyindex/context/cli/equip/dispatch.py:536-543`, `dummyindex/context/cli/equip/dispatch.py:624-626`, `dummyindex/context/cli/equip/dispatch.py:739-742`).
- **Status is not runtime proof** — records, body hashes and `reverify` `ok` show what was prepared, loaded or stored. They prove neither native plugin loading, delegate compliance nor model-quality gains (`dummyindex/context/domains/equip/identity.py:31-50`).
- **Lesson validation is shape-only** — `validate_lesson` checks fields, not truth (`dummyindex/context/domains/equip/lifecycle/library.py:37-46`).
