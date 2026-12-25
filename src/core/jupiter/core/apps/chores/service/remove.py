"""Shared service for removing a chore."""

from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivityRespository
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class ChoreRemoveService:
    """Shared service for removing a chore."""

    async def remove(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        ref_id: EntityId,
    ) -> None:
        """Hard remove a chore and all that hangs off it.

        Callers must have already authorized write access to the chore via ACL.
        Its inbox tasks go through the inbox task remover, which also drops the
        time plan activities that point at them; those that point at the chore
        itself go here.
        """
        chore = await uow.get_for(Chore).load_by_id(ref_id, allow_archived=True)
        chore_link = EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id)

        inbox_tasks_to_remove = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(owner=chore_link, allow_archived=True)
        for inbox_task in inbox_tasks_to_remove:
            await InboxTaskRemoveService().do_it(
                ctx, uow, progress_reporter, inbox_task
            )

        time_plan_activities = await uow.get(
            TimePlanActivityRespository
        ).find_all_generic(target=chore_link, allow_archived=True)
        for time_plan_activity in time_plan_activities:
            await uow.get(TimePlanActivityRespository).remove(
                ctx, time_plan_activity.ref_id
            )

        # The rest of what it owns (its time blocks, note, links and
        # publishing) goes with it the generic way.
        await generic_crown_remover(ctx, uow, progress_reporter, Chore, chore.ref_id)
