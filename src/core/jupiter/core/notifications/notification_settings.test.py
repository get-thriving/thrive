"""Tests for when a user gets their nudges."""

import pytest
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_settings import (
    LATEST_TIME,
    NotificationSettings,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_CTX = make_domain_context()
_HABITS = NotificationKind.HABITS_OF_THE_DAY
_STREAK = NotificationKind.STREAK_LAST_CALL


def _settings() -> NotificationSettings:
    return NotificationSettings.new_notification_settings(_CTX, EntityId("1"))


def test_the_times_start_in_the_evening() -> None:
    """The habits first, and the streak right before bed."""
    assert _settings().time_of(_HABITS) == TimeInDay(19, 0)
    assert _settings().time_of(_STREAK) == TimeInDay(21, 30)


def test_a_time_changes_by_itself() -> None:
    """And the other one stays."""
    changed = _settings().update(
        _CTX, UpdateAction.change_to(TimeInDay(8, 15)), UpdateAction.do_nothing()
    )

    assert changed.time_of(_HABITS) == TimeInDay(8, 15)
    assert changed.time_of(_STREAK) == TimeInDay(21, 30)


def test_a_time_too_close_to_midnight_is_refused() -> None:
    """The cron might not come by in time. The latest one is fine."""
    nothing: UpdateAction[TimeInDay] = UpdateAction.do_nothing()

    _settings().update(_CTX, nothing, UpdateAction.change_to(LATEST_TIME))
    with pytest.raises(InputValidationError, match="23:45"):
        _settings().update(_CTX, nothing, UpdateAction.change_to(TimeInDay(23, 46)))


@pytest.mark.parametrize(
    ("hour", "minute", "is_time"),
    [
        (18, 59, False),
        (19, 0, True),
        (19, 59, True),
        (20, 0, False),
        (0, 0, False),
    ],
)
def test_it_is_time_for_an_hour(hour: int, minute: int, is_time: bool) -> None:
    """From the time on, in case we were down at it."""
    assert _settings().is_time_for(_HABITS, TimeInDay(hour, minute)) == is_time


def test_a_late_nudge_never_goes_into_the_next_day() -> None:
    """Its day is over, and so is what it was about."""
    late = _settings().update(
        _CTX, UpdateAction.do_nothing(), UpdateAction.change_to(LATEST_TIME)
    )

    assert late.is_time_for(_STREAK, TimeInDay(23, 59))
    assert not late.is_time_for(_STREAK, TimeInDay(0, 5))
