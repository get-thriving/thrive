"""Use case for removing a journal."""

from jupiter.core.app import AppCore
from jupiter.core.apps.journals.root import Journal
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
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
class JournalRemoveArgs(JupiterRemoveCrownEntityArgs):
    """JournalRemove args."""

    ref_id: EntityId


@mutation_use_case(
    WorkspaceFeature.JOURNALS, only_for_component=[AppCore.WEBUI, AppCore.API]
)
class JournalRemoveUseCase(JupiterRemoveCrownEntityUseCase[JournalRemoveArgs, None]):
    """Use case for removing a journal."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: JournalRemoveArgs,
    ) -> None:
        """Execute the command's action."""
        await self.check_entity(uow, context.user.ref_id, Journal, args.ref_id)

        # The writing task goes through its remover, which takes it out of
        # the time plans it is in. The note, tag link, publishing and stats go
        # with the journal the generic way.
        writing_tasks = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            owner=EntityLink.std(NamedEntityTag.JOURNAL.value, args.ref_id),
            allow_archived=True,
        )
        for writing_task in writing_tasks:
            await InboxTaskRemoveService().do_it(
                context.domain_context, uow, progress_reporter, writing_task
            )
        await generic_crown_remover(
            context.domain_context, uow, progress_reporter, Journal, args.ref_id
        )
