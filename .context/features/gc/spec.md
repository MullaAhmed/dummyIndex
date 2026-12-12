# Context-hygiene garbage collection

`confidence: EXTRACTED`

GC enumerates `proposals/`, `audits/`, generated equipment and `features/<id>/council/`. It reports signals and a pre-council `Recommendation` (delete, close, review, keep). Host confirms deletion. Source: `dummyindex/context/domains/gc/enumerate.py:27`, `dummyindex/context/domains/gc/recommend.py:18`.

Guards block retirement on in-flight work, durable references, changed hashes and missing fixtures. `--auto` deletes only a clean committed workspace and prints `git restore`. Source: `dummyindex/context/domains/gc/delete.py:151`, `dummyindex/context/domains/gc/recoverable.py:13`.

Equipment is a candidate when its task refs are finished or the baseline no longer makes it. Source: `dummyindex/context/domains/gc/equipment.py:45`, `dummyindex/context/domains/gc/liveness.py:50`.

`gc delete --kind equipment` retires one generated agent or skill. An edited body needs `--force`. A workspace delete also drops its ledger rows (`dummyindex/context/domains/gc/delete.py:314`). Council scratch is review-only. Source: `dummyindex/context/domains/gc/delete.py:369`, `dummyindex/context/domains/gc/recommend.py:58`.

`gc closeout --draft` never overwrites. Orphaned anchor nudges once per session. Source: `dummyindex/context/domains/proposals/draft.py:50`, `dummyindex/context/domains/gc/anchor.py:79`, `dummyindex/context/domains/gc/anchor.py:98`.
