# Proposal implementation map

1. Validate the slug and scaffold four files. Apply consistency and routing without discarding user-owned metadata: `dummyindex/context/domains/proposals/store.py:64-101`, `dummyindex/context/domains/proposals/store.py:137-156`, `dummyindex/context/domains/proposals/store.py:179-203`.
2. The host reviews the seeded manifest (`gc closeout --draft`, `dummyindex/context/domains/proposals/draft.py:20-58`). Verify inventory, accepted snippets, scoped destinations and surviving inbound references: `dummyindex/context/domains/proposals/retirement.py:79-87`, `dummyindex/context/domains/proposals/retirement.py:106-177`.
3. Carry deferred items. Preflight all writes under the shared writer lock. Publish a pending intent first and the receipt last. Failures restore preimages: `dummyindex/context/domains/proposals/closeout.py:88-220`, `dummyindex/context/domains/proposals/closeout.py:501-558`.
4. Resume an interrupted closeout only after review, with `resume_interrupted: true`: `dummyindex/context/domains/proposals/closeout.py:102-105`.

Tests: `tests/context/domains/test_closeout.py`, `tests/context/domains/test_closeout_draft.py`, `tests/context/domains/test_proposals_deferred_closeout.py`.
Usage and schema: `docs/guide/closeout.md`.
