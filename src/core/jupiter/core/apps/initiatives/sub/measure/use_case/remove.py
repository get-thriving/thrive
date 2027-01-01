"""The command for taking something out of an initiative."""

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterRemoveCrownEntityArgs,
    JupiterRemoveCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import use_case_args
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


@use_case_args
class InitiativeMeasureRemoveArgs(JupiterRemoveCrownEntityArgs):
    """Initiative measure remove args."""

    ref_id: EntityId


@mutation_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeMeasureRemoveUseCase(
    JupiterRemoveCrownEntityUseCase[InitiativeMeasureRemoveArgs, None]
):
    """The command for taking something out of an initiative.

    What it is of is left as it is.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: InitiativeMeasureRemoveArgs,
    ) -> None:
        """Execute the command's action."""
        measure = await uow.get_for(InitiativeMeasure).load_by_id(
            args.ref_id, allow_archived=True
        )
        await self.check_entity(
            uow, context.user.ref_id, Initiative, measure.initiative.ref_id
        )

        await generic_crown_remover(
            context.domain_context,
            uow,
            progress_reporter,
            InitiativeMeasure,
            args.ref_id,
        )
