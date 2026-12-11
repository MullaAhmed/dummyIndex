# Lesson boundaries

- `evidence` is required text only. It is not checked against any file.
- `confidence` and `edits` are validated, then dropped. No code reads them.
- Verdicts are author claims. No code measures them.
- Legacy reflections pass the check with `legacy_shape`. Library storage refuses them.
- Errors use `EvolveError`. The name stays after the removal of the evolve loop.
