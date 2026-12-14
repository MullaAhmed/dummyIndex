# Context-hygiene garbage collection

`confidence: EXTRACTED`

GC enumerates `proposals/`, `audits/`, generated equipment and `features/<id>/council/`. It reports signals and a pre-council `Recommendation` (delete, close, review, keep). Council candidates get only review or keep (`dummyindex/context/domains/gc/recommend.py:58`). Host confirms deletion. Source: `dummyindex/context/domains/gc/enumerate.py:27`, `dummyindex/context/domains/gc/recommend.py:18`.

Guards block retirement on in-flight work, durable references, changed hashes and missing fixtures. `--auto` deletes only clean committed targets and prints `git restore`. Source: `dummyindex/context/domains/gc/delete.py:150`, `dummyindex/context/domains/gc/recoverable.py:13`.

Equipment is a candidate when its task refs finish or the baseline drops it. Source: `dummyindex/context/domains/gc/equipment.py:45`, `dummyindex/context/domains/gc/liveness.py:50`.

`gc delete --kind equipment` retires one agent or skill. Edited bodies need `--force`. Workspace deletes drop ledger rows (`dummyindex/context/domains/gc/delete.py:415`). `--kind council` deletes drafts and critiques, not `_council-log.json`. Source: `dummyindex/context/domains/gc/delete.py:280`, `dummyindex/context/domains/gc/delete.py:470`.

`gc closeout --draft` never overwrites. Orphaned anchor nudges once per session. Source: `dummyindex/context/domains/proposals/draft.py:50`, `dummyindex/context/domains/gc/anchor.py:79`, `dummyindex/context/domains/gc/anchor.py:98`.
