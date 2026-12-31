"""Shared service for removing a chore stack."""

from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.service.clear_chores import (
    ChoreStackClearChoresService,
)
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivityRespository
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class ChoreStackRemoveService:
    """Shared service for removing a chore stack."""

    async def remove(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        ref_id: EntityId,
    ) -> None:
        """Hard remove a chore stack and detach member chores.

        The time plan activities that point at the stack go here. Its note,
        links and publishing go with it the generic way. The chores stay.
        """
        chore_stack = await uow.get_for(ChoreStack).load_by_id(
            ref_id, allow_archived=True
        )

        await ChoreStackClearChoresService().do_it(
            ctx, uow, progress_reporter, chore_stack
        )

        time_plan_activities = await uow.get(
            TimePlanActivityRespository
        ).find_all_generic(
            target=EntityLink.std(NamedEntityTag.CHORE_STACK.value, chore_stack.ref_id),
            allow_archived=True,
        )
        for time_plan_activity in time_plan_activities:
            await uow.get(TimePlanActivityRespository).remove(
                ctx, time_plan_activity.ref_id
            )

        await generic_crown_remover(
            ctx, uow, progress_reporter, ChoreStack, chore_stack.ref_id
        )
