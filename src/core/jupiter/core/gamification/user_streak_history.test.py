"""Tests for the last days of the streaks of a user."""

from jupiter.core.gamification.user_streak_at_date import UserStreakAtDate
from jupiter.core.gamification.user_streak_history import UserStreakHistory
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.adate import ADate


def test_is_stored_and_read_back() -> None:
    """With the days in order."""
    history = UserStreakHistory(
        days=[
            UserStreakAtDate(ADate.from_str("2026-06-15"), 3, 1, is_vacation=False),
            UserStreakAtDate(ADate.from_str("2026-06-16"), 0, 0, is_vacation=True),
        ]
    )

    assert stored_and_read_back(history) == history
