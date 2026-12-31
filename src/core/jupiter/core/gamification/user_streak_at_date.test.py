"""Tests for what a day was for the streaks of a user."""

from jupiter.core.gamification.user_streak_at_date import UserStreakAtDate
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.adate import ADate


def test_is_stored_and_read_back() -> None:
    """With how much was done."""
    day = UserStreakAtDate(
        date=ADate.from_str("2026-06-15"),
        inbox_task_cnt=3,
        habit_inbox_task_cnt=1,
        is_vacation=False,
    )

    assert stored_and_read_back(day) == day
