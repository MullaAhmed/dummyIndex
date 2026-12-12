# GC implementation map

1. Enumerate candidates, gather signals, recommend: `dummyindex/context/domains/gc/enumerate.py:27`, `dummyindex/context/domains/gc/signals.py:28`, `dummyindex/context/domains/gc/recommend.py:18`.
2. Equipment facts: `dummyindex/context/domains/gc/equipment.py:45`. One liveness rule: `dummyindex/context/domains/gc/liveness.py:50`.
3. Close material workspaces first. `gc closeout --draft`: `dummyindex/context/cli/gc.py:74`.
4. After confirmation or `--auto`, delete one validated target: `dummyindex/context/domains/gc/delete.py:150`. Equipment: `dummyindex/context/domains/gc/delete.py:470`, under the write lock (`dummyindex/context/domains/gc/delete.py:491`). Council scratch: `dummyindex/context/domains/gc/delete.py:280`, by `--slug` only, no linked folder.
5. Advance the anchor separately (`gc stamp`): `dummyindex/context/domains/gc/anchor.py:132`.

Tests: `tests/context/cli/test_gc_cli.py`, `tests/context/domains/gc/test_delete.py`, `tests/context/domains/gc/test_equipment_delete.py`, `tests/context/domains/test_buildloop_liveness.py`.
