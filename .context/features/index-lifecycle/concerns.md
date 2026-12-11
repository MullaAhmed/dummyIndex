# Index lifecycle — limits

- The first-verify gate passes when any one core doc changed (`reconcile.py:689`). A small edit can prove a large source change.
- A verify clears the acks of its feature (`reconcile.py:590`). Their reasons go with them unless a commit holds them.
- A second run takes an upgrade lock older than 600 seconds (`context_upgrade.py:319`). A slow upgrade can run twice.
- `rebuild --changed` leaves a stale stamp for `context upgrade` (`incremental.py:153`). Without the SessionStart hook the stamp stays old.
- The `enriched_refresh.py:8` docstring says feature docs are never rewritten. The code regenerates `docs.md` and the index (`enriched_refresh.py:212`).
- `source-stale` labels request review (`navigation_refresh.py:154`). Coverage does not prove a parser read every construct.
