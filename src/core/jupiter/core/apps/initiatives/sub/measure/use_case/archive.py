"""The command for archiving an outcome or an effort of an initiative."""

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterArchiveCrownEntityArgs,
    JupiterArchiveCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import use_case_args
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


@use_case_args
class InitiativeMeasureArchiveArgs(JupiterArchiveCrownEntityArgs):
    """Initiative measure archive args."""

    ref_id: EntityId


@mutation_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeMeasureArchiveUseCase(
    JupiterArchiveCrownEntityUseCase[InitiativeMeasureArchiveArgs, None]
):
    """The command for archiving an outcome or an effort of an initiative.

    What it is of is left as it is.
    """

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: InitiativeMeasureArchiveArgs,
    ) -> None:
        """Execute the command's action."""
        measure = await uow.get_for(InitiativeMeasure).load_by_id(
            args.ref_id, allow_archived=True
        )
        await self.check_entity(
            uow, context.user.ref_id, Initiative, measure.initiative.ref_id
        )

        await generic_crown_archiver(
            context.domain_context,
            uow,
            progress_reporter,
            InitiativeMeasure,
            args.ref_id,
            JupiterArchivalReason.USER,
        )
