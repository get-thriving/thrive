"""The moment progress is worked out at."""

from dataclasses import dataclass

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.users.root import User
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp


@dataclass(frozen=True)
class InitiativeMoment:
    """The moment the progress of an initiative is worked out at.

    That is today, until the initiative is finished or its end has passed. From
    then on its progress is settled, and what comes later does not change it.
    """

    start: ADate
    end: ADate
    # The first day that is not over, which is the one after the end at the latest.
    open_day: ADate
    is_settled: bool
    # What was done after this does not count.
    done_by: Timestamp | None

    @staticmethod
    def of(initiative: Initiative, user: User, now: Timestamp) -> "InitiativeMoment":
        """The moment for an initiative, by the clock of a user."""
        end = initiative.end_date.last_day
        today = user.local_date(now)
        open_day = (
            user.local_date(initiative.completed_time)
            if initiative.completed_time is not None
            else today
        )
        return InitiativeMoment(
            start=initiative.start_date.first_day,
            end=end,
            open_day=min(open_day, end.next_day()),
            is_settled=initiative.completed_time is not None or open_day > end,
            done_by=initiative.completed_time,
        )

    @property
    def day(self) -> ADate:
        """The last day of the initiative to look at."""
        return min(self.open_day, self.end)

    @property
    def is_before_the_start(self) -> bool:
        """Whether it is too early to judge anything."""
        return not self.is_settled and self.open_day < self.start

    def has_passed(self, date: ADate) -> bool:
        """Whether a day is over."""
        return date < self.open_day

    def counts(self, when: Timestamp) -> bool:
        """Whether something done at a time was in time to count."""
        return self.done_by is None or when <= self.done_by
