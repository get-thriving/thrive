"""Tests for how a user stands with a streak."""

from jupiter.core.gamification.testing.builders import june_run
from jupiter.core.gamification.user_streak import UserStreak
from jupiter.core.testing.codecs import stored_and_read_back


def test_is_stored_and_read_back() -> None:
    """With the runs there are, and without."""
    going = UserStreak(june_run(2, 3, 4), None, june_run(3, 1, 3), has_today=True)
    ended = UserStreak(None, june_run(2, 3, 4), june_run(3, 1, 3), has_today=False)

    assert stored_and_read_back(going) == going
    assert stored_and_read_back(ended) == ended
