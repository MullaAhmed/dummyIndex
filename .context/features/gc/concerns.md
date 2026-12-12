# GC boundaries

- Status tags are signals, not permission to discard knowledge. Explicit confirmation stays required, except `--auto` on a clean committed workspace.
- The reference scan detects literal paths and common split paths. It cannot prove that no dynamic dependency exists.
- Containment follows symlinks. The shared OS lock serializes cooperating writers only.
- Off-git targets are never auto-deleted. Review handles them (`dummyindex/context/domains/gc/recoverable.py:44-78`).
- `ref_finished` counts a missing workspace as finished. A mistyped but valid ref frees its equipment (`dummyindex/context/domains/gc/liveness.py:64-65`).
