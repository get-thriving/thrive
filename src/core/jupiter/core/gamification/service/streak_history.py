"""The service for getting the last days of the streaks of a user."""

from typing import Final

from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.gamification.service.load_streak_pauses import (
    LoadStreakPausesService,
)
from jupiter.core.gamification.streak_day import StreakDayRepository
from jupiter.core.gamification.user_streak_at_date import UserStreakAtDate
from jupiter.core.gamification.user_streak_history import UserStreakHistory
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork

# How many weeks to show, the current one included.
_WEEKS: Final[int] = 13


class StreakHistoryService:
    """A service for getting the last days of the streaks of a user."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        user: User,
        workspace: Workspace,
        right_now: Timestamp,
    ) -> UserStreakHistory:
        """Retrieve what the days of the last weeks were."""
        today = user.local_date(right_now)
        start_date = today.subtract_days(
            today.the_date.weekday() + 7 * (_WEEKS - 1),
        )
        score_log = await uow.get_for(ScoreLog).load_by_parent(user.ref_id)
        streak_days = {
            streak_day.date: streak_day
            for streak_day in await uow.get(StreakDayRepository).find_all_between_dates(
                score_log.ref_id, start_date, today
            )
        }
        pauses = await LoadStreakPausesService().do_it(
            uow, user, workspace, start_date, today
        )

        days = []
        for idx in range(today.days_since(start_date) + 1):
            date = start_date.add_days(idx)
            streak_day = streak_days.get(date)
            days.append(
                UserStreakAtDate(
                    date=date,
                    inbox_task_cnt=(
                        len(streak_day.inbox_task_ref_ids) if streak_day else 0
                    ),
                    habit_inbox_task_cnt=(
                        len(streak_day.habit_inbox_task_ref_ids) if streak_day else 0
                    ),
                    is_vacation=pauses.is_vacation(date),
                )
            )
        return UserStreakHistory(days=days)
