# Fleet orchestration

Checkpoint parallel proposal work and resumable feature maintenance.

`dummyindex/context/domains/fleetrun.py` owns multi-proposal runs: explicit units, path disjointness, bounded parallelism, checkpoints and budget halts. In-flight units hold paths and slots (`fleetrun.py:836`). The host launches the work. The CLI stores state. Corrupt run state fails with repair instructions, not redispatch.

`dummyindex/context/domains/fleet.py` owns feature-maintenance runs, using council stage order and persisted completion. Maintain (`maintain-<ts>`), restyle (`restyle-<ts>`) and proposal (`run-<id>`) runs use distinct namespaces under `.context/fleet/`.

`dummyindex/context/cli/fleet.py` is the proposal-run interface. `dummyindex/context/cli/maintain.py` drives maintenance. Budget and ETA counters are bookkeeping only.
