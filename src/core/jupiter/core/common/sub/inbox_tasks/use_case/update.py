"""The command for updating a inbox task."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.stats import BigPlanStats, BigPlanStatsRepository
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.service.streak_recorder import (
    HabitStreakRecorderService,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import (
    ALLOWED_INBOX_TASK_OWNER_TYPES,
    InboxTask,
)
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.features import (
    UserFeature,
    WorkspaceFeature,
)
from jupiter.core.gamification.record_streak_result import RecordStreakResult
from jupiter.core.gamification.service.record_score import (
    RecordScoreResult,
    RecordScoreService,
)
from jupiter.core.gamification.service.record_streak import RecordStreakService
from jupiter.core.leaf_support_entity_support import (
    JupiterUpdateLeafSupportEntityArgs,
    JupiterUpdateLeafSupportEntityUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import UnavailableForContextError
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InboxTaskUpdateArgs(JupiterUpdateLeafSupportEntityArgs):
    """InboxTaskUpdate args."""

    ref_id: EntityId
    name: UpdateAction[InboxTaskName]
    status: UpdateAction[InboxTaskStatus]
    is_key: UpdateAction[bool]
    eisen: UpdateAction[Eisen]
    difficulty: UpdateAction[Difficulty]
    actionable_date: UpdateAction[ADate | None]
    due_date: UpdateAction[ADate | None]


@use_case_result
class InboxTaskUpdateResult(UseCaseResultBase):
    """InboxTaskUpdate result."""

    record_score_result: RecordScoreResult | None
    record_streak_result: RecordStreakResult | None
    updated_inbox_task: InboxTask
    updated_big_plan_stats: BigPlanStats | None


class InboxTaskUpdateUseCase(
    JupiterUpdateLeafSupportEntityUseCase[InboxTaskUpdateArgs, InboxTaskUpdateResult]
):
    """The command for updating a inbox task's generic properties."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: InboxTaskUpdateArgs,
    ) -> InboxTaskUpdateResult:
        """Execute the command's action."""
        workspace = context.workspace
        _, inbox_task = await self.load_for_owner(
            uow,
            InboxTaskCollection,
            InboxTask,
            args.ref_id,
            context.user.ref_id,
            workspace.ref_id,
            ALLOWED_INBOX_TASK_OWNER_TYPES,
            AccessLevel.WRITER,
        )

        updated_big_plan_stats: BigPlanStats | None = None
        big_plan = None
        if inbox_task.owner.the_type == NamedEntityTag.BIG_PLAN.value:
            big_plan = await uow.get_for(BigPlan).load_by_id(inbox_task.owner.ref_id)

            if not workspace.is_feature_available(WorkspaceFeature.BIG_PLANS):
                raise UnavailableForContextError(WorkspaceFeature.BIG_PLANS)

        new_inbox_task = inbox_task.update(
            ctx=context.domain_context,
            name=args.name,
            is_key=args.is_key,
            status=args.status,
            eisen=args.eisen,
            difficulty=args.difficulty,
            actionable_date=args.actionable_date,
            due_date=args.due_date,
        )

        new_inbox_task = await uow.get_for(InboxTask).save(new_inbox_task)

        if big_plan is not None:
            await self._process_big_plan_stats(
                uow,
                progress_reporter,
                context,
                inbox_task,
                new_inbox_task,
                big_plan,
            )
            big_plan_stats = await uow.get(BigPlanStatsRepository).find_all(
                [big_plan.ref_id]
            )
            updated_big_plan_stats = big_plan_stats[0] if big_plan_stats else None

        await self._process_streak_marks(
            uow,
            progress_reporter,
            context,
            new_inbox_task,
        )

        record_score_result = None
        record_streak_result = None
        if context.user.is_feature_available(UserFeature.GAMIFICATION):
            record_score_result = await RecordScoreService().record_task(
                context.domain_context, uow, context.user, new_inbox_task
            )
            record_streak_result = await RecordStreakService().record_task(
                context.domain_context, uow, context.user, workspace, new_inbox_task
            )

        return InboxTaskUpdateResult(
            record_score_result=record_score_result,
            record_streak_result=record_streak_result,
            updated_inbox_task=new_inbox_task,
            updated_big_plan_stats=updated_big_plan_stats,
        )

    async def _process_big_plan_stats(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        inbox_task_before_update: InboxTask,
        inbox_task_after_update: InboxTask,
        big_plan: BigPlan,
    ) -> None:
        if (
            not inbox_task_before_update.is_completed
            and inbox_task_after_update.is_completed
        ):
            await uow.get(BigPlanStatsRepository).mark_inbox_task_done(
                big_plan.ref_id,
            )
        elif (
            inbox_task_before_update.is_completed
            and not inbox_task_after_update.is_completed
        ):
            await uow.get(BigPlanStatsRepository).mark_inbox_task_undone(
                big_plan.ref_id,
            )

    async def _process_streak_marks(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        inbox_task: InboxTask,
    ) -> None:
        if inbox_task.owner.the_type != NamedEntityTag.HABIT.value:
            return

        habit = await uow.get_for(Habit).load_by_id(inbox_task.owner.ref_id)
        await HabitStreakRecorderService().update_with_status(
            ctx=context.domain_context,
            uow=uow,
            habit=habit,
            inbox_task=inbox_task,
        )
        await progress_reporter.mark_updated(habit)
