"""Tests for the overview of the streaks of a user."""

from jupiter.core.gamification.testing.builders import june_run
from jupiter.core.gamification.user_streak import UserStreak
from jupiter.core.gamification.user_streak_overview import UserStreakOverview
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.adate import ADate


def test_is_stored_and_read_back() -> None:
    """Without habits, there is nothing about them."""
    run = june_run(2, 14, 15)
    overview = UserStreakOverview(
        today=ADate.from_str("2026-06-15"),
        any_task=UserStreak(run, None, run, has_today=True),
        any_habit=None,
        vacation_until=ADate.from_str("2026-06-20"),
    )

    assert stored_and_read_back(overview) == overview
