"""The days which pause the streaks of a user."""

from dataclasses import dataclass

from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.framework.base.adate import ADate


@dataclass(frozen=True)
class StreakPauses:
    """The days which pause the streaks of a user, when nothing is done on them.

    A vacation pauses both streaks. A day no daily habit has a task for pauses
    the any-habit one, so that habits that skip weekends do not break it.
    """

    # The first and last day of each vacation.
    vacations: list[tuple[ADate, ADate]]
    # The days some daily habit has a task for.
    daily_habit_dates: frozenset[ADate]

    def is_paused(self, kind: StreakKind, date: ADate) -> bool:
        """Whether a day with nothing done on it leaves a streak be."""
        if self.is_vacation(date):
            return True
        return kind == StreakKind.ANY_HABIT and date not in self.daily_habit_dates

    def is_vacation(self, date: ADate) -> bool:
        """Whether a day is in a vacation."""
        return any(start <= date and date <= end for start, end in self.vacations)

    def vacation_until(self, date: ADate) -> ADate | None:
        """The last day of the vacation a day is in, and of those right after it."""
        if not self.is_vacation(date):
            return None
        while self.is_vacation(date.next_day()):
            date = date.next_day()
        return date
