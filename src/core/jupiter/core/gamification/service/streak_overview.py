"""A service for getting the streaks overview for a user."""

from functools import partial

from jupiter.core.common.streak_run import StreakRun
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.gamification.service.load_streak_pauses import (
    LoadStreakPausesService,
)
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.gamification.streak_pauses import StreakPauses
from jupiter.core.gamification.streak_stats import (
    StreakStats,
    StreakStatsRepository,
)
from jupiter.core.gamification.user_streak import UserStreak
from jupiter.core.gamification.user_streak_overview import UserStreakOverview
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork


class StreakOverviewService:
    """A service for getting the streaks overview for a user."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        user: User,
        workspace: Workspace,
        right_now: Timestamp,
    ) -> UserStreakOverview:
        """Get the streaks overview for a user."""
        today = user.local_date(right_now)
        score_log = await uow.get_for(ScoreLog).load_by_parent(user.ref_id)
        stats_by_kind = {
            stats.kind: stats
            for stats in await uow.get(StreakStatsRepository).find_all(score_log.ref_id)
        }

        # Only the days since the runs ended can have broken them.
        run_end_dates = [
            stats.last_run.end_date
            for stats in stats_by_kind.values()
            if stats.last_run
        ]
        pauses = await LoadStreakPausesService().do_it(
            uow, user, workspace, min([*run_end_dates, today]), today
        )

        return UserStreakOverview(
            today=today,
            any_task=self._streak_of(
                stats_by_kind.get(StreakKind.ANY_TASK),
                StreakKind.ANY_TASK,
                pauses,
                today,
            ),
            any_habit=(
                self._streak_of(
                    stats_by_kind.get(StreakKind.ANY_HABIT),
                    StreakKind.ANY_HABIT,
                    pauses,
                    today,
                )
                if workspace.is_feature_available(WorkspaceFeature.HABITS)
                else None
            ),
            vacation_until=pauses.vacation_until(today),
        )

    @staticmethod
    def _streak_of(
        stats: StreakStats | None, kind: StreakKind, pauses: StreakPauses, today: ADate
    ) -> UserStreak:
        last_run: StreakRun | None = stats.last_run if stats else None
        goes_on = last_run is not None and not last_run.is_broken_before(
            today, partial(pauses.is_paused, kind)
        )
        return UserStreak(
            current_run=last_run if goes_on else None,
            last_run=None if goes_on else last_run,
            best_run=stats.best_run if stats else None,
            has_today=last_run is not None and last_run.end_date >= today,
        )
