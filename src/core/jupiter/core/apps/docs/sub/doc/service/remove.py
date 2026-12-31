"""A service for removing a doc."""

from jupiter.core.apps.docs.sub.doc.root import Doc
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class DocRemoveService:
    """A service for removing a doc."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        doc: Doc,
    ) -> None:
        """Remove a doc with its note, links and publishing."""
        await generic_crown_remover(ctx, uow, progress_reporter, Doc, doc.ref_id)
