"""Shared service for removing a big plan."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.unlink_dependencies import (
    BigPlanUnlinkDependenciesService,
)
from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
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


class BigPlanRemoveService:
    """Shared service for removing a big plan."""

    async def remove(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        reporter: ProgressReporter,
        ref_id: EntityId,
    ) -> None:
        """Remove a big plan, its milestones, and all that hangs off either.

        Its inbox tasks go through the inbox task remover, which also drops the
        time plan activities that point at them. The generic remover follows
        what an entity owns, not what it contains, so the milestones, which the
        big plan contains, go one by one before the big plan.
        """
        big_plan = await uow.get_for(BigPlan).load_by_id(
            ref_id,
            allow_archived=True,
        )

        inbox_tasks_to_remove = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            allow_archived=True,
            owner=EntityLink.std(NamedEntityTag.BIG_PLAN.value, ref_id),
        )
        for inbox_task in inbox_tasks_to_remove:
            await InboxTaskRemoveService().do_it(ctx, uow, reporter, inbox_task)

        # Milestones are accessed as children of the already-authorized big plan.
        milestones = await uow.get_for(BigPlanMilestone).find_all_generic(
            parent_ref_id=big_plan.ref_id,
            allow_archived=True,
        )
        for milestone in milestones:
            await generic_crown_remover(
                ctx, uow, reporter, BigPlanMilestone, milestone.ref_id
            )

        time_plan_activities_for_big_plan = await uow.get(
            TimePlanActivityRespository
        ).find_all_generic(
            target=EntityLink.std(NamedEntityTag.BIG_PLAN.value, big_plan.ref_id),
            allow_archived=True,
        )
        for time_plan_activity in time_plan_activities_for_big_plan:
            await uow.get(TimePlanActivityRespository).remove(
                ctx,
                time_plan_activity.ref_id,
            )

        await BigPlanUnlinkDependenciesService().unlink_dependencies(
            ctx,
            uow,
            reporter,
            big_plan,
        )

        # The stats, the plan's own time blocks, its note, its tag, location
        # and contact links and its publishing go with it the generic way.
        await generic_crown_remover(ctx, uow, reporter, BigPlan, big_plan.ref_id)
