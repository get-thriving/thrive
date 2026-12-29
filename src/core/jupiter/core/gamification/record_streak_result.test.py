"""Tests for the result of recording a task in the streaks."""

from jupiter.core.gamification.record_streak_result import RecordStreakResult
from jupiter.core.gamification.testing.builders import june_run
from jupiter.core.gamification.user_streak import UserStreak
from jupiter.core.gamification.user_streak_overview import UserStreakOverview
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.adate import ADate


def test_is_stored_and_read_back() -> None:
    """With where it leaves the streaks."""
    run = june_run(2, 14, 15)
    result = RecordStreakResult(
        has_new_any_task_day=True,
        has_new_any_habit_day=False,
        streak_overview=UserStreakOverview(
            today=ADate.from_str("2026-06-15"),
            any_task=UserStreak(run, None, run, has_today=True),
            any_habit=None,
            vacation_until=None,
        ),
    )

    assert stored_and_read_back(result) == result
