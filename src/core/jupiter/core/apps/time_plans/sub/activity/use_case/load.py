"""Use case for loading a time plan activity activity."""

from typing import cast

from jupiter.core.app import AppCore
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.load import (
    BigPlanLoadResult,
    BigPlanLoadService,
)
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.service.load import ChoreLoadResult, ChoreLoadService
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.service.load import (
    ChoreStackLoadResult,
    ChoreStackLoadService,
)
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.service.load import (
    HabitLoadResult,
    HabitLoadService,
)
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.service.load import (
    HabitStackLoadResult,
    HabitStackLoadService,
)
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.service.load import TodoTaskLoadResult, TodoTaskLoadService
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.service.load import (
    InboxTaskLoadResult,
    InboxTaskLoadService,
)
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.crown_entity_support import (
    JupiterLoadCrownEntityArgs,
    JupiterLoadCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.gather_settled import gather_settled
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)

_TargetBundle = tuple[
    InboxTask | None,
    InboxTaskLoadResult | None,
    BigPlan | None,
    BigPlanLoadResult | None,
    TodoTask | None,
    TodoTaskLoadResult | None,
    Habit | None,
    HabitLoadResult | None,
    HabitStack | None,
    HabitStackLoadResult | None,
    Chore | None,
    ChoreLoadResult | None,
    ChoreStack | None,
    ChoreStackLoadResult | None,
]


@use_case_args
class TimePlanActivityLoadArgs(JupiterLoadCrownEntityArgs):
    """TimePlanActivityLoadArgs."""

    ref_id: EntityId
    allow_archived: bool | None


@use_case_result
class TimePlanActivityLoadResult(UseCaseResultBase):
    """TimePlanActivityLoadResult."""

    time_plan_activity: TimePlanActivity
    target_inbox_task: InboxTask | None
    target_inbox_task_info: InboxTaskLoadResult | None
    target_big_plan: BigPlan | None
    target_big_plan_info: BigPlanLoadResult | None
    target_todo_task: TodoTask | None
    target_todo_task_info: TodoTaskLoadResult | None
    target_habit: Habit | None
    target_habit_info: HabitLoadResult | None
    target_habit_stack: HabitStack | None
    target_habit_stack_info: HabitStackLoadResult | None
    target_chore: Chore | None
    target_chore_info: ChoreLoadResult | None
    target_chore_stack: ChoreStack | None
    target_chore_stack_info: ChoreStackLoadResult | None
    note: Note | None
    time_event_blocks: list[TimeEventInDayBlock]


@readonly_use_case(
    WorkspaceFeature.TIME_PLANS, only_for_component=[AppCore.WEBUI, AppCore.API]
)
class TimePlanActivityLoadUseCase(
    JupiterLoadCrownEntityUseCase[TimePlanActivityLoadArgs, TimePlanActivityLoadResult]
):
    """Use case for loading a time plan activity activity."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: TimePlanActivityLoadArgs,
    ) -> TimePlanActivityLoadResult:
        """Execute the command's action."""
        allow_archived = args.allow_archived or False
        workspace = context.workspace

        time_plan_activity = await self.load_entity(
            uow,
            context.user.ref_id,
            TimePlanActivity,
            args.ref_id,
            allow_archived=allow_archived,
        )

        activity_owner_link = EntityLink.std(
            NamedEntityTag.TIME_PLAN_ACTIVITY.value,
            time_plan_activity.ref_id,
        )

        async def load_target() -> _TargetBundle:
            target_inbox_task = None
            target_inbox_task_info = None
            target_big_plan = None
            target_big_plan_info = None
            target_todo_task = None
            target_todo_task_info = None
            target_habit = None
            target_habit_info = None
            target_habit_stack = None
            target_habit_stack_info = None
            target_chore = None
            target_chore_info = None
            target_chore_stack = None
            target_chore_stack_info = None
            # Activity targets are loadable whenever the activity is — access to the
            # time plan / activity does not require separate ACL on the target.
            if time_plan_activity.is_target_inbox_task:
                target_inbox_task = await uow.get_for(InboxTask).load_by_id(
                    time_plan_activity.target.ref_id,
                    allow_archived=allow_archived,
                )
                target_inbox_task_info = await InboxTaskLoadService().do_it(
                    uow,
                    target_inbox_task,
                    user_ref_id=context.user.ref_id,
                    allow_archived=allow_archived,
                )
            elif time_plan_activity.is_target_big_plan:
                if workspace.is_feature_available(WorkspaceFeature.BIG_PLANS):
                    target_big_plan = await uow.get_for(BigPlan).load_by_id(
                        time_plan_activity.target.ref_id,
                        allow_archived=allow_archived,
                    )
                    target_big_plan_info = await BigPlanLoadService().do_it(
                        uow,
                        workspace.ref_id,
                        target_big_plan,
                        user_ref_id=context.user.ref_id,
                        allow_archived=allow_archived,
                    )
            elif time_plan_activity.is_target_todo_task:
                if workspace.is_feature_available(WorkspaceFeature.TODO_TASK):
                    target_todo_task = await uow.get_for(TodoTask).load_by_id(
                        time_plan_activity.target.ref_id,
                        allow_archived=allow_archived,
                    )
                    target_todo_task_info = await TodoTaskLoadService().do_it(
                        uow,
                        workspace.ref_id,
                        target_todo_task,
                        user_ref_id=context.user.ref_id,
                        allow_archived=allow_archived,
                    )
            elif time_plan_activity.is_target_habit:
                if workspace.is_feature_available(WorkspaceFeature.HABITS):
                    target_habit = await uow.get_for(Habit).load_by_id(
                        time_plan_activity.target.ref_id,
                        allow_archived=allow_archived,
                    )
                    target_habit_info = await HabitLoadService(
                        self._time_provider
                    ).do_it(
                        uow,
                        workspace.ref_id,
                        target_habit,
                        user_ref_id=context.user.ref_id,
                        allow_archived=allow_archived,
                    )
            elif time_plan_activity.is_target_habit_stack:
                if workspace.is_feature_available(WorkspaceFeature.HABITS):
                    target_habit_stack = await uow.get_for(HabitStack).load_by_id(
                        time_plan_activity.target.ref_id,
                        allow_archived=allow_archived,
                    )
                    target_habit_stack_info = await HabitStackLoadService().do_it(
                        uow,
                        target_habit_stack,
                        user_ref_id=context.user.ref_id,
                        allow_archived=allow_archived,
                    )
            elif time_plan_activity.is_target_chore:
                if workspace.is_feature_available(WorkspaceFeature.CHORES):
                    target_chore = await uow.get_for(Chore).load_by_id(
                        time_plan_activity.target.ref_id,
                        allow_archived=allow_archived,
                    )
                    target_chore_info = await ChoreLoadService().do_it(
                        uow,
                        workspace.ref_id,
                        target_chore,
                        user_ref_id=context.user.ref_id,
                        allow_archived=allow_archived,
                    )
            else:
                # A chore stack, the last kind of target.
                if workspace.is_feature_available(WorkspaceFeature.CHORES):
                    target_chore_stack = await uow.get_for(ChoreStack).load_by_id(
                        time_plan_activity.target.ref_id,
                        allow_archived=allow_archived,
                    )
                    target_chore_stack_info = await ChoreStackLoadService().do_it(
                        uow,
                        target_chore_stack,
                        user_ref_id=context.user.ref_id,
                        allow_archived=allow_archived,
                    )
            return (
                target_inbox_task,
                target_inbox_task_info,
                target_big_plan,
                target_big_plan_info,
                target_todo_task,
                target_todo_task_info,
                target_habit,
                target_habit_info,
                target_habit_stack,
                target_habit_stack_info,
                target_chore,
                target_chore_info,
                target_chore_stack,
                target_chore_stack_info,
            )

        note, time_event_blocks, target_bundle = cast(
            tuple[Note | None, list[TimeEventInDayBlock], _TargetBundle],
            await gather_settled(
                uow.get(NoteRepository).load_optional_for_owner(
                    activity_owner_link,
                    allow_archived=allow_archived,
                ),
                uow.get_for(TimeEventInDayBlock).find_all_generic(
                    allow_archived=False,
                    owner=activity_owner_link,
                ),
                load_target(),
            ),
        )
        (
            target_inbox_task,
            target_inbox_task_info,
            target_big_plan,
            target_big_plan_info,
            target_todo_task,
            target_todo_task_info,
            target_habit,
            target_habit_info,
            target_habit_stack,
            target_habit_stack_info,
            target_chore,
            target_chore_info,
            target_chore_stack,
            target_chore_stack_info,
        ) = target_bundle

        return TimePlanActivityLoadResult(
            time_plan_activity=time_plan_activity,
            target_inbox_task=target_inbox_task,
            target_inbox_task_info=target_inbox_task_info,
            target_big_plan=target_big_plan,
            target_big_plan_info=target_big_plan_info,
            target_todo_task=target_todo_task,
            target_todo_task_info=target_todo_task_info,
            target_habit=target_habit,
            target_habit_info=target_habit_info,
            target_habit_stack=target_habit_stack,
            target_habit_stack_info=target_habit_stack_info,
            target_chore=target_chore,
            target_chore_info=target_chore_info,
            target_chore_stack=target_chore_stack,
            target_chore_stack_info=target_chore_stack_info,
            note=note,
            time_event_blocks=time_event_blocks,
        )
