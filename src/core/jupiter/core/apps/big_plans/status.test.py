"""Tests for the status of a big plan."""

import pytest
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.testing.codecs import read, stored_and_read_back

_NOT_STARTED = BigPlanStatus.NOT_STARTED
_IN_PROGRESS = BigPlanStatus.IN_PROGRESS
_BLOCKED = BigPlanStatus.BLOCKED
_NOT_DONE = BigPlanStatus.NOT_DONE
_DONE = BigPlanStatus.DONE


@pytest.mark.parametrize(
    ("status", "not_started", "working", "working_or_more", "completed"),
    [
        (_NOT_STARTED, True, False, False, False),
        (_IN_PROGRESS, False, True, True, False),
        (_BLOCKED, False, True, True, False),
        (_NOT_DONE, False, False, True, True),
        (_DONE, False, False, True, True),
    ],
)
def test_a_status_is_not_started_working_or_completed(
    status: BigPlanStatus,
    not_started: bool,
    working: bool,
    working_or_more: bool,
    completed: bool,
) -> None:
    """And workable while it is not completed."""
    assert status.is_not_started is not_started
    assert status.is_working is working
    assert status.is_working_or_more is working_or_more
    assert status.is_completed is completed
    assert status.is_workable is not completed


def test_the_statuses_are_ordered_as_work_goes() -> None:
    """From not started to done."""
    assert sorted([_DONE, _NOT_STARTED, _BLOCKED, _NOT_DONE, _IN_PROGRESS]) == [
        _NOT_STARTED,
        _IN_PROGRESS,
        _BLOCKED,
        _NOT_DONE,
        _DONE,
    ]
    assert _NOT_STARTED < _DONE
    assert _DONE >= _NOT_DONE


def test_a_status_is_compared_only_with_a_status() -> None:
    """Not with its value."""
    with pytest.raises(Exception, match="Cannot compare"):
        _ = _DONE < "done"


def test_the_workable_and_completed_statuses_split_them_all() -> None:
    """In their order."""
    assert BigPlanStatus.all_workable_statuses() == [
        _NOT_STARTED,
        _IN_PROGRESS,
        _BLOCKED,
    ]
    assert BigPlanStatus.all_completed_statuses() == [_NOT_DONE, _DONE]


def test_a_status_goes_to_the_database_and_back() -> None:
    """As its value."""
    assert read(BigPlanStatus, "in-progress") is _IN_PROGRESS
    assert stored_and_read_back(_DONE) is _DONE
