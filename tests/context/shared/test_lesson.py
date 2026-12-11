import pytest

from dummyindex.context.shared.errors import EvolveError
from dummyindex.context.shared.lesson import (
    Confidence,
    Verdict,
    validate_lesson,
)

pytestmark = pytest.mark.unit

TARGET = ".context/conventions/testing.md"


def _raw(**over: object) -> dict:
    return {
        "cue": "cache edited",
        "lesson": "invalidate on digest change",
        "evidence": "closeout build",
        "confidence": "high",
        **over,
    }


def test_valid_lesson_round_trips() -> None:
    edits = [{"component": "skill", "change": "cut", "verdict": "confounded"}]
    check = validate_lesson(_raw(edits=edits))
    assert not check.legacy_shape
    assert check.lesson.confidence is Confidence.HIGH
    assert check.lesson.edits[0].verdict is Verdict.CONFOUNDED
    assert check.lesson.to_dict()["edits"] == edits


@pytest.mark.parametrize("name", ["cue", "lesson", "evidence", "confidence"])
@pytest.mark.parametrize("bad", ["missing", "", "  ", 3])
def test_missing_or_empty_field_rejected(name: str, bad: object) -> None:
    raw = _raw()
    if bad == "missing":
        del raw[name]
    else:
        raw[name] = bad
    with pytest.raises(EvolveError):
        validate_lesson(raw)


def test_list_of_lessons_rejected() -> None:
    with pytest.raises(EvolveError, match="not a list"):
        validate_lesson([_raw(), _raw()])


def test_bad_confidence_and_verdict_rejected() -> None:
    with pytest.raises(EvolveError, match="confidence"):
        validate_lesson(_raw(confidence="certain"))
    edit = {"component": "a", "change": "b", "verdict": "great"}
    with pytest.raises(EvolveError, match="verdict"):
        validate_lesson(_raw(edits=[edit]))
    with pytest.raises(EvolveError):
        validate_lesson(_raw(edits=["nope"]))


def test_legacy_reflection_flagged_not_rejected() -> None:
    legacy = {"target": TARGET, "rule_id": "x", "body": "b", "verified": True}
    check = validate_lesson(legacy)
    assert check.legacy_shape and check.lesson is None
    with pytest.raises(EvolveError):
        validate_lesson({})
