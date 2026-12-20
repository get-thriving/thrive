"""A service for archiving a doc."""

from jupiter.core.apps.docs.sub.doc.root import Doc
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


class DocArchiveService:
    """A service for archiving a doc."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        doc: Doc,
        archival_reason: JupiterArchivalReason,
    ) -> None:
        """Archive a doc with its note, links and publishing."""
        await generic_crown_archiver(
            ctx, uow, progress_reporter, Doc, doc.ref_id, archival_reason
        )
