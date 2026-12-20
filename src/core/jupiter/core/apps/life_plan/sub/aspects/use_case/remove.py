"""Use case for removing a aspect."""

from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.aspects.service.reassign_child_aspects import (
    AspectReassignChildAspectsService,
)
from jupiter.core.apps.life_plan.sub.aspects.service.reassign_linked_entities import (
    AspectReassignLinkedEntitiesService,
)
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterRemoveCrownEntityArgs,
    JupiterRemoveCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import use_case_args
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


@use_case_args
class AspectRemoveArgs(JupiterRemoveCrownEntityArgs):
    """Aspect remove args."""

    ref_id: EntityId
    backup_aspect_ref_id: EntityId | None


@mutation_use_case(WorkspaceFeature.LIFE_PLAN)
class AspectRemoveUseCase(JupiterRemoveCrownEntityUseCase[AspectRemoveArgs, None]):
    """The command for removing a aspect."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: AspectRemoveArgs,
    ) -> None:
        """Execute the command's action."""
        workspace = context.workspace

        aspect = await self.load_entity(uow, context.user.ref_id, Aspect, args.ref_id)

        if aspect.is_root:
            raise InputValidationError("The root aspect cannot be removed")

        backup_aspect_ref_id = (
            args.backup_aspect_ref_id or aspect.surely_parent_aspect_ref_id
        )
        new_aspect = await self.load_entity(
            uow, context.user.ref_id, Aspect, backup_aspect_ref_id
        )
        if new_aspect.ref_id == aspect.ref_id:
            raise InputValidationError("An aspect cannot be its own backup")
        if new_aspect.life_plan.ref_id != aspect.life_plan.ref_id:
            raise InputValidationError(
                "The backup aspect must be in the same life plan"
            )

        life_plan = await uow.get_for(LifePlan).load_by_id(aspect.life_plan.ref_id)
        await AspectReassignChildAspectsService().reassign_child_aspects(
            context.domain_context,
            uow,
            progress_reporter,
            life_plan,
            aspect,
        )

        await AspectReassignLinkedEntitiesService().reassign_linked_entities(
            context.domain_context,
            uow,
            progress_reporter,
            workspace,
            aspect,
            new_aspect,
        )

        await generic_crown_remover(
            context.domain_context, uow, progress_reporter, Aspect, args.ref_id
        )
