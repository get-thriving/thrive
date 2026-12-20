"""Use case for removing a time_plan."""

from jupiter.core.app import AppCore
from jupiter.core.apps.time_plans.life_plan_links import (
    TimePlanAspectLinkRepository,
    TimePlanChapterLinkRepository,
    TimePlanGoalLinkRepository,
)
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.common.sub.tags.sub.link.service.remove import TagLinkRemoveService
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterRemoveCrownEntityArgs,
    JupiterRemoveCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import use_case_args
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


@use_case_args
class TimePlanRemoveArgs(JupiterRemoveCrownEntityArgs):
    """Args."""

    ref_id: EntityId


@mutation_use_case(
    WorkspaceFeature.TIME_PLANS, only_for_component=[AppCore.WEBUI, AppCore.API]
)
class TimePlanRemoveUseCase(JupiterRemoveCrownEntityUseCase[TimePlanRemoveArgs, None]):
    """Use case for removing a time_plan."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: TimePlanRemoveArgs,
    ) -> None:
        """Execute the command's action."""
        time_plan = await self.load_entity(
            uow, context.user.ref_id, TimePlan, args.ref_id
        )
        tag_link_remove_service = TagLinkRemoveService()
        await tag_link_remove_service.remove_for_entity(
            context.domain_context,
            uow,
            EntityLink.std(NamedEntityTag.TIME_PLAN.value, time_plan.ref_id),
        )
        # The generic remover follows what an entity owns, not what it
        # contains, so the activities, which the plan contains, go first.
        activities = await uow.get_for(TimePlanActivity).find_all(
            time_plan.ref_id, allow_archived=True
        )
        for activity in activities:
            await generic_crown_remover(
                context.domain_context,
                uow,
                progress_reporter,
                TimePlanActivity,
                activity.ref_id,
            )
        await generic_crown_remover(
            context.domain_context, uow, progress_reporter, TimePlan, args.ref_id
        )

        await uow.get(TimePlanChapterLinkRepository).remove_all_for_time_plan(
            args.ref_id
        )
        await uow.get(TimePlanAspectLinkRepository).remove_all_for_time_plan(
            args.ref_id
        )
        await uow.get(TimePlanGoalLinkRepository).remove_all_for_time_plan(args.ref_id)
