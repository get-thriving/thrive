"""Shared service for removing a habit stack."""

from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.service.clear_habits import (
    HabitStackClearHabitsService,
)
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivityRespository
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class HabitStackRemoveService:
    """Shared service for removing a habit stack."""

    async def remove(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        ref_id: EntityId,
    ) -> None:
        """Hard remove a habit stack and detach member habits.

        The time plan activities that point at the stack go here. Its note,
        links and publishing go with it the generic way. The habits stay.
        """
        habit_stack = await uow.get_for(HabitStack).load_by_id(
            ref_id, allow_archived=True
        )
        await HabitStackClearHabitsService().do_it(
            ctx, uow, progress_reporter, habit_stack
        )
        time_plan_activities = await uow.get(
            TimePlanActivityRespository
        ).find_all_generic(
            target=EntityLink.std(NamedEntityTag.HABIT_STACK.value, habit_stack.ref_id),
            allow_archived=True,
        )
        for time_plan_activity in time_plan_activities:
            await uow.get(TimePlanActivityRespository).remove(
                ctx, time_plan_activity.ref_id
            )
        await generic_crown_remover(
            ctx, uow, progress_reporter, HabitStack, habit_stack.ref_id
        )
