"""Tests for the days which pause the streaks."""

from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.gamification.streak_pauses import StreakPauses
from jupiter.framework.base.adate import ADate


def _june(day: int) -> ADate:
    return ADate.from_components(2026, 6, day)


_PAUSES = StreakPauses(
    vacations=[(_june(5), _june(7)), (_june(8), _june(9))],
    daily_habit_dates=frozenset([_june(1), _june(6)]),
)


def test_a_vacation_pauses_both() -> None:
    """Its first and last day too, with or without habits to do."""
    for kind in StreakKind:
        assert _PAUSES.is_paused(kind, _june(5))
        assert _PAUSES.is_paused(kind, _june(6))
        assert _PAUSES.is_paused(kind, _june(9))


def test_a_day_with_no_daily_habit_pauses_the_habits_one() -> None:
    """There is always some task to do."""
    assert not _PAUSES.is_paused(StreakKind.ANY_HABIT, _june(1))
    assert _PAUSES.is_paused(StreakKind.ANY_HABIT, _june(2))
    assert not _PAUSES.is_paused(StreakKind.ANY_TASK, _june(2))


def test_a_vacation_goes_on_through_the_one_right_after() -> None:
    """Outside of one there is no last day."""
    assert _PAUSES.vacation_until(_june(4)) is None
    assert _PAUSES.vacation_until(_june(5)) == _june(9)
    assert _PAUSES.vacation_until(_june(9)) == _june(9)
