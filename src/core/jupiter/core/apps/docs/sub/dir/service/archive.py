"""Archive a directory and its contents."""

from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.doc.root import DocRepository
from jupiter.core.apps.docs.sub.doc.service.archive import DocArchiveService
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


class DirArchiveService:
    """Archives a directory, nested directories, and all docs inside them.

    The caller must enforce writer access on the root directory being archived.
    Child directories and docs are archived without per-entity ACL checks: if the
    user can archive the parent, they can archive the entire subtree.
    """

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        dir_entity: Dir,
        archival_reason: JupiterArchivalReason,
    ) -> None:
        """Archive a directory and its contents recursively."""
        if dir_entity.archived:
            return

        if dir_entity.is_root:
            raise Exception("Cannot archive the root directory.")

        child_dirs = await uow.get_for(Dir).find_all_generic(
            parent_ref_id=dir_entity.doc_collection.ref_id,
            allow_archived=True,
            parent_dir_ref_id=[dir_entity.ref_id],
        )

        for child_dir in child_dirs:
            await self.do_it(ctx, uow, progress_reporter, child_dir, archival_reason)

        docs = await uow.get(DocRepository).find_all_for_parent_dir(
            doc_collection_ref_id=dir_entity.doc_collection.ref_id,
            parent_dir_ref_id=dir_entity.ref_id,
            allow_archived=True,
        )

        doc_archive = DocArchiveService()
        for doc in docs:
            await doc_archive.do_it(ctx, uow, progress_reporter, doc, archival_reason)

        # Its tag link and publishing go with it.
        await generic_crown_archiver(
            ctx, uow, progress_reporter, Dir, dir_entity.ref_id, archival_reason
        )
