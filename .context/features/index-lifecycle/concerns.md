# Index lifecycle — limits

- The first-verify gate passes when any one core doc changed (`reconcile.py:689`). A small edit can prove a large source change.
- A verify clears the acks of its feature (`reconcile.py:590`). Their reasons go with them unless a commit holds them.
- A crashed upgrade leaves its lock. A second run reclaims it after 600 seconds (`context_upgrade.py:340`). A heartbeat touches the lock of a live run, so a slow upgrade does not run twice (`context_upgrade.py:310-326`).
- `rebuild --changed` leaves a stale stamp for `context upgrade` (`incremental.py:153`). Without the SessionStart hook the stamp stays old.
- `source-stale` labels request review (`navigation_refresh.py:154`). Coverage does not prove a parser read every construct.
