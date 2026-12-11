# Lesson implementation

1. Models and parsing: `lesson/models.py:20-98`. Closed enums: `lesson/enums.py:8-22`.
   Exports: `lesson/__init__.py:9-19`.
2. Equip library: `equip/lifecycle/library.py:37-46` maps errors to `EquipError`
   and refuses legacy shape. It is the only product caller.

Tests: `tests/context/shared/test_lesson.py`. They cover round trip, field
rejection, list rejection, bad confidence and verdict, and legacy shape.
