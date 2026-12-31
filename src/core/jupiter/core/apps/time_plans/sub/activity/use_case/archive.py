"""Use case for archiving a time plan activity."""

from jupiter.core.app import AppCore
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
)
from jupiter.core.crown_entity_support import (
    JupiterArchiveCrownEntityArgs,
    JupiterArchiveCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.entity import CrownEntity
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import (
    mutation_use_case,
)
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


@use_case_args
class TimePlanActivityArchiveArgs(JupiterArchiveCrownEntityArgs):
    """Args."""

    ref_id: EntityId


@use_case_result
class TimePlanActivityArchiveResult(UseCaseResultBase):
    """Result."""

    archived_time_plan_activities: list[TimePlanActivity]


@mutation_use_case(
    WorkspaceFeature.TIME_PLANS, only_for_component=[AppCore.WEBUI, AppCore.API]
)
class TimePlanActivityArchiveUseCase(
    JupiterArchiveCrownEntityUseCase[
        TimePlanActivityArchiveArgs, TimePlanActivityArchiveResult
    ]
):
    """Use case for archiving a time plan activity."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: TimePlanActivityArchiveArgs,
    ) -> TimePlanActivityArchiveResult:
        """Execute the command's action."""
        archived_ref_ids: list[EntityId] = []
        activity = await self.load_entity(
            uow, context.user.ref_id, TimePlanActivity, args.ref_id
        )

        async def archive(ref_id: EntityId) -> None:
            await generic_crown_archiver(
                context.domain_context,
                uow,
                progress_reporter,
                TimePlanActivity,
                ref_id,
                JupiterArchivalReason.USER,
            )
            archived_ref_ids.append(ref_id)

        async def activities_in_the_plan(
            targets: list[EntityLink],
        ) -> list[TimePlanActivity]:
            return await self.find_all_generic(
                uow,
                context.user.ref_id,
                TimePlanActivity,
                parent_ref_id=activity.parent_ref_id,
                allow_archived=False,
                target=targets,
            )

        async def archive_the_activities_of_the_tasks_of(owner: EntityLink) -> None:
            inbox_tasks = await uow.get(
                InboxTaskRepository
            ).find_all_for_owner_created_desc(allow_archived=True, owner=owner)
            for task_activity in await activities_in_the_plan(
                [EntityLink.std(InboxTask.__name__, it.ref_id) for it in inbox_tasks]
            ):
                await archive(task_activity.ref_id)

        # The activities in the plan of the tasks of what it is for go with it.
        owners: list[tuple[bool, type[CrownEntity]]] = [
            (activity.is_target_big_plan, BigPlan),
            (activity.is_target_todo_task, TodoTask),
            (activity.is_target_habit, Habit),
            (activity.is_target_chore, Chore),
        ]
        for is_target, owner_class in owners:
            if is_target:
                await self.check_entity(
                    uow, context.user.ref_id, owner_class, activity.target.ref_id
                )
                await archive_the_activities_of_the_tasks_of(activity.target)

        # And so do those of the members of a stack, with those of their tasks.
        stacks: list[tuple[bool, type[CrownEntity], type[Habit | Chore]]] = [
            (activity.is_target_habit_stack, HabitStack, Habit),
            (activity.is_target_chore_stack, ChoreStack, Chore),
        ]
        for is_target, stack_class, member_class in stacks:
            if is_target:
                await self.check_entity(
                    uow, context.user.ref_id, stack_class, activity.target.ref_id
                )
                members = await uow.get_for(member_class).find_all_generic(
                    parent_ref_id=None,
                    allow_archived=True,
                    stack_ref_id=activity.target.ref_id,
                )
                for member_activity in await activities_in_the_plan(
                    [EntityLink.std(member_class.__name__, m.ref_id) for m in members]
                ):
                    await archive_the_activities_of_the_tasks_of(member_activity.target)
                    await archive(member_activity.ref_id)

        await archive(args.ref_id)
        return TimePlanActivityArchiveResult(
            archived_time_plan_activities=[
                await uow.get_for(TimePlanActivity).load_by_id(
                    ref_id, allow_archived=True
                )
                for ref_id in archived_ref_ids
            ]
        )
