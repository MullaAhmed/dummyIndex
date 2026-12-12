# GC boundaries

- Status tags are signals, not permission to discard knowledge. Explicit confirmation stays required, except `--auto` on a clean committed target.
- The reference scan detects literal paths and common split paths. It cannot prove that no dynamic dependency exists.
- Containment follows symlinks. The shared OS lock serializes cooperating writers only.
- Off-git targets are never auto-deleted. Review handles them (`dummyindex/context/domains/gc/recoverable.py:55-89`).
- `ref_finished` counts a missing workspace as finished. A mistyped but valid ref frees its equipment (`dummyindex/context/domains/gc/liveness.py:64-65`).
- Council delete has no liveness guard. Only the skill and playbook rule protects a running council (`tests/test_skills_doc_hygiene.py:393-405`).
