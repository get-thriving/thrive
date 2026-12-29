"""A run of days in a row on which something was done."""

from collections.abc import Callable, Iterable

from jupiter.framework.base.adate import ADate
from jupiter.framework.value import CompositeValue, value


@value
class StreakRun(CompositeValue):
    """A run of days in a row on which something was done.

    Paused days inside of it neither end it nor add to it, so it can span more
    days than it counts.
    """

    days: int
    start_date: ADate
    end_date: ADate

    @staticmethod
    def find_all(
        done_dates: Iterable[ADate], is_paused: Callable[[ADate], bool]
    ) -> list["StreakRun"]:
        """The runs the days make up, oldest first."""
        runs: list[StreakRun] = []
        for date in sorted(set(done_dates)):
            if runs and not runs[-1].is_broken_before(date, is_paused):
                runs[-1] = StreakRun(
                    days=runs[-1].days + 1,
                    start_date=runs[-1].start_date,
                    end_date=date,
                )
            else:
                runs.append(StreakRun(days=1, start_date=date, end_date=date))
        return runs

    @staticmethod
    def find_best(runs: Iterable["StreakRun"]) -> "StreakRun | None":
        """The longest of some runs, the first one of those as long."""
        return max(runs, key=lambda run: run.days, default=None)

    def is_broken_before(self, date: ADate, is_paused: Callable[[ADate], bool]) -> bool:
        """Whether a day was missed after the run and before a date."""
        day = self.end_date.next_day()
        while day < date:
            if not is_paused(day):
                return True
            day = day.next_day()
        return False
