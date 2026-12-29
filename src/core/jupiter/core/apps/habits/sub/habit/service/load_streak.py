"""A service for working out the streak of a habit."""

from jupiter.core.apps.habits.habit_streak import HabitStreak
from jupiter.core.apps.habits.streak_mark import HabitStreakMarkRepository
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.streak_inactive_period.root import (
    HabitStreakInactivePeriod,
)
from jupiter.core.common import schedules
from jupiter.core.common.streak_run import StreakRun
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.framework.base.adate import ADate
from jupiter.framework.storage.repository import DomainUnitOfWork


class LoadHabitStreakService:
    """A service for working out the streak of a habit, from its marks.

    A day counts if all of the habit's tasks for it are done, as it is shown on
    the habit's calendar. One with no task, or marked inactive, is skipped.
    """

    async def do_it(
        self, uow: DomainUnitOfWork, habit: Habit, today: ADate
    ) -> HabitStreak:
        """Work out the current and the best run."""
        marks = await uow.get(HabitStreakMarkRepository).find_all(habit.ref_id)
        inactive_periods = await uow.get_for(HabitStreakInactivePeriod).find_all(
            habit.ref_id, allow_archived=False
        )
        # The days of a week or a month have marks from its first one on, and
        # its tasks can still be done until it is over.
        open_from = schedules.get_schedule(
            period=habit.gen_params.period,
            name=habit.name,
            right_now=today.to_timestamp_at_start_of_day(),
        ).first_day

        done_dates = []
        missed_dates = set()
        for mark in marks:
            if mark.date > today or any(
                period.start_date <= mark.date and mark.date <= period.end_date
                for period in inactive_periods
            ):
                continue
            if mark.statuses and all(
                status == InboxTaskStatus.DONE for status in mark.statuses.values()
            ):
                done_dates.append(mark.date)
            elif mark.date < open_from:
                missed_dates.add(mark.date)

        def is_paused(date: ADate) -> bool:
            return date not in missed_dates

        runs = StreakRun.find_all(done_dates, is_paused)
        return HabitStreak(
            current_run=(
                runs[-1]
                if runs and not runs[-1].is_broken_before(today, is_paused)
                else None
            ),
            best_run=StreakRun.find_best(runs),
        )
