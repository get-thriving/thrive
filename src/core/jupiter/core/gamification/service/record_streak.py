"""A service that records what days count in the streaks of a user."""

from functools import partial

from jupiter.core.common.streak_run import StreakRun
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gamification.record_streak_result import RecordStreakResult
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.gamification.service.load_streak_pauses import (
    LoadStreakPausesService,
)
from jupiter.core.gamification.service.streak_overview import StreakOverviewService
from jupiter.core.gamification.streak_day import StreakDay, StreakDayRepository
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.gamification.streak_stats import (
    StreakStats,
    StreakStatsRepository,
)
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork


class RecordStreakService:
    """A service that records what days count in the streaks of a user."""

    async def record_task(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        user: User,
        workspace: Workspace,
        inbox_task: InboxTask,
    ) -> RecordStreakResult | None:
        """Record a task that was just changed. Nothing comes back if nothing did."""
        today = user.local_date(ctx.action_timestamp)
        is_done = inbox_task.status == InboxTaskStatus.DONE
        # A task that is not done is only taken back from today: the days that
        # are over stay as they were.
        date = self._done_date(ctx, user, inbox_task) if is_done else today

        score_log = await uow.get_for(ScoreLog).load_by_parent(user.ref_id)
        repository = uow.get(StreakDayRepository)
        stored_day = await repository.load_by_key_optional((score_log.ref_id, date))
        old_day = stored_day or StreakDay.new_streak_day(ctx, score_log.ref_id, date)
        new_day = (
            old_day.add_task(ctx, inbox_task)
            if is_done
            else old_day.remove_task(ctx, inbox_task)
        )
        if new_day == old_day:
            return None

        if new_day.counts_for(StreakKind.ANY_TASK):
            await repository.upsert_all([new_day])
        else:
            await repository.remove(new_day.key)

        changes = {
            kind: new_day.counts_for(kind) != old_day.counts_for(kind)
            for kind in StreakKind
        }
        if any(changes.values()):
            await self._refresh_stats(ctx, uow, user, workspace, score_log.ref_id)

        is_new_today = is_done and date == today
        return RecordStreakResult(
            has_new_any_task_day=is_new_today and changes[StreakKind.ANY_TASK],
            has_new_any_habit_day=is_new_today
            and changes[StreakKind.ANY_HABIT]
            and workspace.is_feature_available(WorkspaceFeature.HABITS),
            streak_overview=await StreakOverviewService().do_it(
                uow, user, workspace, ctx.action_timestamp
            ),
        )

    async def fill_in(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        user: User,
        workspace: Workspace,
        inbox_tasks: list[InboxTask],
    ) -> None:
        """Record tasks done in the past that are missing from their days.

        This works the streaks out again too, whether any was missing or not, as
        the vacations and the habits that pause them could have changed.
        """
        score_log = await uow.get_for(ScoreLog).load_by_parent(user.ref_id)
        repository = uow.get(StreakDayRepository)
        stored_days = {
            streak_day.date: streak_day
            for streak_day in await repository.find_all(score_log.ref_id)
        }

        days = dict(stored_days)
        for inbox_task in inbox_tasks:
            if inbox_task.status != InboxTaskStatus.DONE:
                continue
            date = self._done_date(ctx, user, inbox_task)
            day = days.get(date) or StreakDay.new_streak_day(
                ctx, score_log.ref_id, date
            )
            days[date] = day.add_task(ctx, inbox_task)

        await repository.upsert_all(
            [day for date, day in days.items() if day != stored_days.get(date)]
        )
        await self._refresh_stats(ctx, uow, user, workspace, score_log.ref_id)

    @staticmethod
    def _done_date(ctx: DomainContext, user: User, inbox_task: InboxTask) -> ADate:
        """The day a done task was marked so."""
        return user.local_date(inbox_task.completed_time or ctx.action_timestamp)

    @staticmethod
    async def _refresh_stats(
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        user: User,
        workspace: Workspace,
        score_log_ref_id: EntityId,
    ) -> None:
        """Work out the streaks from all the days."""
        streak_days = await uow.get(StreakDayRepository).find_all(score_log_ref_id)
        runs_by_kind: dict[StreakKind, list[StreakRun]] = {
            kind: [] for kind in StreakKind
        }
        if streak_days:
            dates = [streak_day.date for streak_day in streak_days]
            pauses = await LoadStreakPausesService().do_it(
                uow, user, workspace, min(dates), max(dates)
            )
            for kind in StreakKind:
                runs_by_kind[kind] = StreakRun.find_all(
                    [day.date for day in streak_days if day.counts_for(kind)],
                    partial(pauses.is_paused, kind),
                )

        await uow.get(StreakStatsRepository).upsert_all(
            [
                StreakStats.new_streak_stats(ctx, score_log_ref_id, kind, runs)
                for kind, runs in runs_by_kind.items()
            ]
        )
