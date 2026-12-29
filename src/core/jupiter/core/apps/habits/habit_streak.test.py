"""Tests for how a habit is going."""

from jupiter.core.apps.habits.habit_streak import HabitStreak
from jupiter.core.common.streak_run import StreakRun
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.adate import ADate


def test_is_stored_and_read_back() -> None:
    """With and without a run going on."""
    run = StreakRun(3, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-03"))

    for streak in (HabitStreak(run, run), HabitStreak(None, run)):
        assert stored_and_read_back(streak) == streak
