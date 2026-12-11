# Lesson records

`confidence: EXTRACTED`

A lesson is one validated `cue`, `lesson`, `evidence` and `confidence` record.
`validate_lesson` is the only shape check. Source: `dummyindex/context/shared/lesson/models.py:81`.

Required fields are non-empty strings. `confidence` is `low|medium|high`.
A list is rejected; the check takes exactly one object.
`models.py:81-98`, `enums.py:8`, `tests/context/shared/test_lesson.py:25-58`.

Optional `edits` rows are `{component, change, verdict}`. Verdict is
`helped|hurt|no_observed_effect|confounded`. Prefer `confounded` to invented attribution.
`models.py:20-33,70-78`, `enums.py:16`.

A pre-change reflection has no lesson fields. It is not rejected. It returns
`legacy_shape` (`models.py:85-86`). Library storage refuses it:
`equip/lifecycle/library.py:37-46`.

The feature exports only `Lesson`, `Edit`, `LessonCheck`, `Confidence`, `Verdict` and
`validate_lesson` (`lesson/__init__.py:9-19`). The removed evolve loop used to
turn a lesson into a rule. Closeout and audit no longer read a lesson.
The only product caller is `equip/lifecycle/library.py:37-46`.
