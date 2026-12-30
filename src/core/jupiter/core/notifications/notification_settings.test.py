"""Tests for which nudges a user gets, and when."""

from typing import TypeVar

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

_T = TypeVar("_T")

_CTX = make_domain_context()
_HABITS = NotificationKind.HABITS_OF_THE_DAY
_STREAK = NotificationKind.STREAK_LAST_CALL


def _settings() -> NotificationSettings:
    return NotificationSettings.new_notification_settings(_CTX, EntityId("1"))


def _changed(
    settings: NotificationSettings,
    *,
    wants_habits: bool | None = None,
    wants_streak: bool | None = None,
    habits_time: TimeInDay | None = None,
    streak_time: TimeInDay | None = None,
) -> NotificationSettings:
    def or_nothing(value: _T | None) -> UpdateAction[_T]:
        if value is None:
            return UpdateAction.do_nothing()
        return UpdateAction.change_to(value)

    return settings.update(
        _CTX,
        or_nothing(wants_habits),
        or_nothing(wants_streak),
        or_nothing(habits_time),
        or_nothing(streak_time),
    )


def test_a_user_starts_with_every_kind() -> None:
    """They still need a device that is on."""
    assert all(_settings().wants(kind) for kind in NotificationKind)


def test_a_kind_is_turned_off_by_itself() -> None:
    """And on again, with its time as it was."""
    off = _changed(_settings(), wants_habits=False)
    assert not off.wants(_HABITS)
    assert off.wants(_STREAK)
    assert off.time_of(_HABITS) == TimeInDay(19, 0)

    neither = _changed(off, wants_streak=False)
    assert not any(neither.wants(kind) for kind in NotificationKind)

    assert _changed(off, wants_habits=True).wants(_HABITS)


def test_the_times_start_in_the_evening() -> None:
    """The habits first, and the streak right before bed."""
    assert _settings().time_of(_HABITS) == TimeInDay(19, 0)
    assert _settings().time_of(_STREAK) == TimeInDay(21, 30)


def test_a_time_changes_by_itself() -> None:
    """And the other one stays."""
    changed = _changed(_settings(), habits_time=TimeInDay(8, 15))

    assert changed.time_of(_HABITS) == TimeInDay(8, 15)
    assert changed.time_of(_STREAK) == TimeInDay(21, 30)


def test_a_time_too_close_to_midnight_is_refused() -> None:
    """The cron might not come by in time. The latest one is fine."""
    _changed(_settings(), streak_time=LATEST_TIME)
    with pytest.raises(InputValidationError, match="23:45"):
        _changed(_settings(), streak_time=TimeInDay(23, 46))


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
    late = _changed(_settings(), streak_time=LATEST_TIME)

    assert late.is_time_for(_STREAK, TimeInDay(23, 59))
    assert not late.is_time_for(_STREAK, TimeInDay(0, 5))
