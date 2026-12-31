"""Tests for the kind of a time plan activity."""

import pytest
from jupiter.core.apps.time_plans.sub.activity.kind import TimePlanActivityKind
from jupiter.core.testing.codecs import read, stored_and_read_back

_FINISH = TimePlanActivityKind.FINISH
_PROGRESS = TimePlanActivityKind.MAKE_PROGRESS


def test_finishing_comes_before_making_progress() -> None:
    """In the order they are declared."""
    assert _FINISH < _PROGRESS
    assert sorted([_PROGRESS, _FINISH]) == [_FINISH, _PROGRESS]
    assert max(_FINISH, _PROGRESS) == _PROGRESS


def test_a_kind_is_compared_only_with_a_kind() -> None:
    """Anything else is a mistake."""
    with pytest.raises(Exception, match="Cannot compare with str"):
        _ = _FINISH < "finish"


def test_a_kind_is_stored_and_read_back() -> None:
    """By its value."""
    assert stored_and_read_back(_PROGRESS) == _PROGRESS
    assert read(TimePlanActivityKind, "finish") == _FINISH
