"""What to say about a streak that ends tonight."""

from typing import Final

from jupiter.core.common.url_path import UrlPath
from jupiter.core.gamification.service.load_streak_pauses import (
    LoadStreakPausesService,
)
from jupiter.core.gamification.service.streak_overview import StreakOverviewService
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.gamification.user_streak import UserStreak
from jupiter.core.notifications.notification import Notification
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork

# A shorter one is not much to lose.
_MIN_DAYS: Final[int] = 3

_PATH: Final[UrlPath] = UrlPath("/app/workspace/core/inbox-tasks")


class SayStreakLastCallService:
    """Say which streak ends tonight and what would keep it, if one does.

    A habit keeps both streaks and any other task just the one of any task, so when both
    are at stake it is a habit that is asked for.
    """

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        user: User,
        workspace: Workspace,
        right_now: Timestamp,
    ) -> Notification | None:
        """The nudge, or None when there is nothing to say."""
        overview = await StreakOverviewService().do_it(uow, user, workspace, right_now)
        today = overview.today
        pauses = await LoadStreakPausesService().do_it(
            uow, user, workspace, today, today
        )

        def days_at_stake(kind: StreakKind, streak: UserStreak | None) -> int | None:
            if (
                streak is None
                or streak.current_run is None
                or streak.has_today
                or streak.current_run.days < _MIN_DAYS
                or pauses.is_paused(kind, today)
            ):
                return None
            return streak.current_run.days

        any_task = days_at_stake(StreakKind.ANY_TASK, overview.any_task)
        any_habit = days_at_stake(StreakKind.ANY_HABIT, overview.any_habit)
        if any_task is not None and any_habit is not None:
            title = (
                f"Your {any_task}-day streaks end at midnight"
                if any_task == any_habit
                else f"Your {any_task}-day streak and {any_habit}-day habit streak"
                " end at midnight"
            )
            text = "Any habit keeps them both."
        elif any_task is not None:
            title = f"Your {any_task}-day streak ends at midnight"
            text = "Any task keeps it."
        elif any_habit is not None:
            title = f"Your {any_habit}-day habit streak ends at midnight"
            text = "Any habit keeps it."
        else:
            return None

        return Notification(
            title=title,
            text=text,
            path=_PATH,
            expires_at=user.end_of_local_day(right_now),
        )
