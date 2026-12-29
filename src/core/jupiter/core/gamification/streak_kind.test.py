"""Tests for the kind of a streak."""

from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.testing.codecs import read, stored


def test_is_stored_as_its_value() -> None:
    """And read back from it."""
    assert stored(StreakKind.ANY_TASK) == "any-task"
    assert read(StreakKind, "any-habit") == StreakKind.ANY_HABIT
