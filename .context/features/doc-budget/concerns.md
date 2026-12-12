# Doc budget: concerns

`confidence: EXTRACTED`

- `reseed` raises any entry (`dummyindex/context/domains/docbudget/ratchet.py:231-249`). `restyle stamp` calls it, so a grown rewrite lifts its own ceiling (`dummyindex/context/domains/restyle/run.py:300-308`).
- Deletion resets growth. Update drops entries for missing docs (`dummyindex/context/domains/docbudget/ratchet.py:197-228`).
- A missing ratchet gives no growth guard (`dummyindex/context/domains/docbudget/ratchet.py:128-131`).
- The token guard counts tokens per doc, not position. Swapped numerals pass, and added tokens only warn (`dummyindex/context/domains/restyle/snapshot.py:57-62`).
- `stamp` writes both ratchets before `meta.json`. A failed meta write leaves re-seeded ratchets without a ruleset (`dummyindex/context/domains/restyle/run.py:317-322`).
- `done` restores the snapshot mtime. Mtime drift then hides the rewrite (`dummyindex/context/domains/restyle/run.py:265-267`).
- Two glob lists define curated scope. They can diverge (`dummyindex/context/domains/restyle/run.py:61-70`, `dummyindex/context/domains/docbudget/ratchet.py:50-61`).
- A malformed ratchet line is fatal. Stale well-formed entries stay silent until `--update-ratchet` (`dummyindex/context/domains/docbudget/ratchet.py:128-145`).
- Non-UTF-8 files score zero style violations (`dummyindex/context/domains/docbudget/style.py:234-240`).
- Style splits sentences only before uppercase letters (`dummyindex/context/domains/docbudget/style.py:39`).
