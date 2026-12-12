# Doc budget: concerns

`confidence: EXTRACTED`

- `reseed` raises any entry (`dummyindex/context/domains/docbudget/ratchet.py:236-254`). `restyle stamp` calls it, so a grown rewrite lifts its own ceiling (`dummyindex/context/domains/restyle/run.py:290-298`).
- Deletion resets growth. Update drops entries for missing docs (`dummyindex/context/domains/docbudget/ratchet.py:202-233`).
- A missing ratchet gives no growth guard (`dummyindex/context/domains/docbudget/ratchet.py:133-136`).
- The token guard counts tokens per doc, not position. Swapped numerals pass, and added tokens only warn (`dummyindex/context/domains/restyle/snapshot.py:57-62`).
- `done` restores the snapshot mtime. Mtime drift then hides the rewrite (`dummyindex/context/domains/restyle/run.py:255-257`).
- A malformed ratchet line is fatal. Stale well-formed entries stay silent until `--update-ratchet` (`dummyindex/context/domains/docbudget/ratchet.py:133-150`).
- Non-UTF-8 files score zero style violations (`dummyindex/context/domains/docbudget/style.py:234-240`).
- Style splits sentences only before uppercase letters (`dummyindex/context/domains/docbudget/style.py:39`).
