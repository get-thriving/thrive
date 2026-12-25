"""Shared service for archiving a chore stack."""

from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.chores.sub.stack.service.clear_chores import (
    ChoreStackClearChoresService,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


class ChoreStackArchiveService:
    """Shared service for archiving a chore stack."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        chore_stack: ChoreStack,
        archival_reason: JupiterArchivalReason,
    ) -> None:
        """Archive a stack and detach it from member chores.

        Its note, links and publishing go with it the generic way.
        """
        if chore_stack.archived:
            return

        await ChoreStackClearChoresService().do_it(
            ctx, uow, progress_reporter, chore_stack
        )

        await generic_crown_archiver(
            ctx,
            uow,
            progress_reporter,
            ChoreStack,
            chore_stack.ref_id,
            archival_reason,
        )
