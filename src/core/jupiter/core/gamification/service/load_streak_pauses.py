"""A service for loading the days which pause the streaks of a user."""

from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.habits.streak_mark import HabitStreakMarkRepository
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.vacations.collection import VacationCollection
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.gamification.streak_pauses import StreakPauses
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.adate import ADate
from jupiter.framework.storage.repository import DomainUnitOfWork


class LoadStreakPausesService:
    """A service for loading the days which pause the streaks of a user."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        user: User,
        workspace: Workspace,
        start_date: ADate,
        end_date: ADate,
    ) -> StreakPauses:
        """Load the pauses: every vacation, and the habits between two dates."""
        vacation_collection = await uow.get_for(VacationCollection).load_by_parent(
            workspace.ref_id
        )
        vacations = await uow.get_for(Vacation).find_all(
            vacation_collection.ref_id, allow_archived=True
        )

        habit_collection = await uow.get_for(HabitCollection).load_by_parent(
            workspace.ref_id
        )
        # An archived habit had its tasks too.
        habits = await uow.get_for(Habit).find_all(
            habit_collection.ref_id, allow_archived=True
        )
        daily_habit_dates = await uow.get(
            HabitStreakMarkRepository
        ).find_active_dates_for_habits(
            [
                habit.ref_id
                for habit in habits
                if habit.gen_params.period == RecurringTaskPeriod.DAILY
            ],
            start_date,
            end_date,
        )

        return StreakPauses(
            vacations=[
                (vacation.start_date, self._end_date_of(user, vacation))
                for vacation in vacations
            ],
            daily_habit_dates=frozenset(daily_habit_dates),
        )

    @staticmethod
    def _end_date_of(user: User, vacation: Vacation) -> ADate:
        """The last day of a vacation, which ends early when it is archived.

        So putting away one from last year does not take its days back, and
        calling off one that is to come does.
        """
        if vacation.archived_time is None:
            return vacation.end_date
        return min(vacation.end_date, user.local_date(vacation.archived_time))
