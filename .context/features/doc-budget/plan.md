# Doc budget: implementation map

`confidence: EXTRACTED`

1. Ceilings, ratchet paths, ruleset: `dummyindex/context/domains/docbudget/constants.py:20-32`.
2. Core: `dummyindex/context/domains/docbudget/ratchet.py:99-264`. `scan`, `check`, `update_ratchet`, `reseed`.
3. Style lint: `dummyindex/context/domains/docbudget/style.py:179-240`.
4. CLI: `dummyindex/context/cli/check.py:236-333` runs each group.
5. Restyle: `dummyindex/context/domains/restyle/run.py:132-333`. Token guard: `dummyindex/context/domains/restyle/snapshot.py:34-62`. Wire: `dummyindex/context/cli/restyle.py:21-337`.
6. Tests: `tests/context/domains/docbudget/`, `tests/context/domains/restyle/`, `tests/test_repo_doc_style.py`.

## Flow

Check: read ratchet, `scan`, compare with `check`, print violations, exit 1 on any.

Restyle: `begin` snapshots docs. `next` gives a brief. `done` guards tokens. `stamp` re-seeds.

## Boundaries

- Groups run only under `check --budget` or `--style`.
- Writes go through `write_text_atomic` (`dummyindex/context/domains/docbudget/ratchet.py:160`).
