"""Tests for how feasible a time plan activity is."""

import pytest
from jupiter.core.apps.time_plans.sub.activity.feasability import (
    TimePlanActivityFeasability,
)
from jupiter.core.testing.codecs import read, stored_and_read_back

_MUST = TimePlanActivityFeasability.MUST_DO
_NICE = TimePlanActivityFeasability.NICE_TO_HAVE
_STRETCH = TimePlanActivityFeasability.STRETCH


def test_what_must_be_done_comes_first() -> None:
    """Then what is nice to have, then the stretch."""
    assert sorted([_STRETCH, _MUST, _NICE]) == [_MUST, _NICE, _STRETCH]
    assert _NICE < _STRETCH
    assert not _STRETCH < _MUST


def test_a_feasability_is_compared_only_with_a_feasability() -> None:
    """Anything else is a mistake."""
    with pytest.raises(Exception, match="Cannot compare with int"):
        _ = _MUST < 1


def test_a_feasability_is_stored_and_read_back() -> None:
    """By its value."""
    assert stored_and_read_back(_NICE) == _NICE
    assert read(TimePlanActivityFeasability, "stretch") == _STRETCH
