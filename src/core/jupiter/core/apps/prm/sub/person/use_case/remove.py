"""Remove a person."""

from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.service.remove import PersonRemoveService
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


@use_case_args
class PersonRemoveArgs(JupiterRemoveCrownEntityArgs):
    """PersonFindArgs."""

    ref_id: EntityId


@mutation_use_case(WorkspaceFeature.PRM)
class PersonRemoveUseCase(JupiterRemoveCrownEntityUseCase[PersonRemoveArgs, None]):
    """The command for removing a person."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: PersonRemoveArgs,
    ) -> None:
        """Execute the command's action."""
        person = await self.load_entity(uow, context.user.ref_id, Person, args.ref_id)
        # The circle links live under the person's PRM, not the caller's.
        prm = await uow.get_for(PRM).load_by_id(person.parent_ref_id)
        await PersonRemoveService().do_it(
            context.domain_context, uow, progress_reporter, prm, person
        )
