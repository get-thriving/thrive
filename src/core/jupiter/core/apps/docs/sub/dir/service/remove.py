"""Remove a directory and its contents."""

from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.doc.root import DocRepository
from jupiter.core.apps.docs.sub.doc.service.remove import DocRemoveService
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class DirRemoveService:
    """Removes a directory, nested directories, and all docs inside them.

    The caller must enforce writer access on the root directory being removed.
    Child directories and docs are removed without per-entity ACL checks: if the
    user can remove the parent, they can remove the entire subtree.
    """

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        dir_entity: Dir,
    ) -> None:
        """Remove a directory and its contents recursively."""
        if dir_entity.is_root:
            raise Exception("Cannot remove the root directory.")

        child_dirs = await uow.get_for(Dir).find_all_generic(
            parent_ref_id=dir_entity.doc_collection.ref_id,
            allow_archived=True,
            parent_dir_ref_id=[dir_entity.ref_id],
        )

        for child_dir in child_dirs:
            await self.do_it(ctx, uow, progress_reporter, child_dir)

        docs = await uow.get(DocRepository).find_all_for_parent_dir(
            doc_collection_ref_id=dir_entity.doc_collection.ref_id,
            parent_dir_ref_id=dir_entity.ref_id,
            allow_archived=True,
        )

        doc_remove = DocRemoveService()
        for doc in docs:
            await doc_remove.do_it(ctx, uow, progress_reporter, doc)

        # Its tag link and publishing go with it.
        await generic_crown_remover(ctx, uow, progress_reporter, Dir, dir_entity.ref_id)
