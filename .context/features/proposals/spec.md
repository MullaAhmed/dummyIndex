# Proposal store and closeout

`confidence: EXTRACTED`

Proposals are disposable planning workspaces headed by `proposal.json`, with `spec.md`, `plan.md`, and `checklist.md`. The CLI scaffolds them. The active host authors the plan.
Source: `dummyindex/context/domains/proposals/store.py:64-101`.

Closeout reviews every file hash and classifies accepted lessons, decisions, evidence and fixtures, or records a discard reason. Accepted text appends to existing durable Markdown homes. Fixtures copy into stable `tests/` locations without overwriting different content. Paths, hashes, inbound references and destination preimages are checked before writes. A hash ignores a line-ending change in UTF-8 text.
Source: `dummyindex/context/domains/proposals/closeout.py:88-220`, `dummyindex/context/domains/proposals/retirement.py:54-69`, `dummyindex/context/domains/proposals/retirement.py:106-155`.

`context build --proposal S --closeout FILE` and `context gc closeout --kind audit` apply the same knowledge boundary. Neither deletes a workspace. Success exits 0 and an error exits 2. Closeout runs no learning step and refuses an unknown manifest key.
Source: `dummyindex/context/domains/proposals/closeout.py:48-95`, `dummyindex/context/cli/gc.py:72-121`, `dummyindex/context/cli/build_loop/dispatch.py:190-209`.

A receipt under `.context/gc/closeouts/` keeps source revision and reviewed inventory. It also keeps unit hashes, owned paths, supersession reasons and pending verification. `implemented`, `evaluated`, `applied` and `verified` stay distinct (`dummyindex/context/domains/proposals/retirement.py:100-103`, `dummyindex/context/domains/proposals/closeout.py:192-210`).

Each unticked deferred checklist item moves to pending verification. It does not keep implemented work open. A checklist with only deferred items cannot close as completed. Templates forbid live-testing steps. `live-ok` marks false positives.
Source: `dummyindex/context/domains/proposals/closeout.py:341-359`, `dummyindex/context/domains/proposals/closeout.py:447-493`, `dummyindex/context/domains/proposals/store.py:234-242`, `tests/context/domains/test_proposals_deferred_closeout.py:49-97`.
