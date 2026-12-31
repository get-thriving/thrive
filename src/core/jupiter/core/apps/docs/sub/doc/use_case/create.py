"""Use case for creating a doc."""

from jupiter.core.app import AppCore
from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.docs.service.replicate_dir_hierarchy_rights import (
    ReplicateDirHierarchyRightsService,
)
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.docs.sub.doc.idempotency_key import DocIdempotencyKey
from jupiter.core.apps.docs.sub.doc.name import DocName
from jupiter.core.apps.docs.sub.doc.root import Doc, DocRepository
from jupiter.core.common.sub.access.sub.status.service.owner_user_ref_ids_for_entities import (
    OwnerUserRefIdsForEntitiesService,
)
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.notes.content_block import OneOfNoteContentBlock
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterCreateCrownEntityArgs,
    JupiterCreateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class DocCreateArgs(JupiterCreateCrownEntityArgs):
    """DocCreate args."""

    idempotency_key: DocIdempotencyKey
    name: DocName
    content: list[OneOfNoteContentBlock]
    parent_dir_ref_id: EntityId


@use_case_result
class DocCreateResult(UseCaseResultBase):
    """DocCreate result."""

    new_doc: Doc
    new_note: Note


@mutation_use_case(WorkspaceFeature.DOCS, exclude_component=[AppCore.CLI])
class DocCreateUseCase(JupiterCreateCrownEntityUseCase[DocCreateArgs, DocCreateResult]):
    """Use case for creating a doc."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: DocCreateArgs,
    ) -> DocCreateResult:
        """Execute the command's action."""
        parent_dir = await self.load_entity(
            uow, context.user.ref_id, Dir, args.parent_dir_ref_id
        )

        # Docs belong with the directory they sit in, so a writer on a shared
        # directory files the doc in the directory owner's workspace, and the
        # doc is the directory owner's. See ADR 0011.
        owner_workspace_ref_id = await self.find_entity_workspace(uow, parent_dir)
        owners = await OwnerUserRefIdsForEntitiesService().do_it(
            uow, [EntityLink.std(NamedEntityTag.DIR.value, parent_dir.ref_id)]
        )
        owner_ref_id = owners.get(parent_dir.ref_id, context.user.ref_id)
        doc_collection = await uow.get_for(DocCollection).load_by_parent(
            owner_workspace_ref_id
        )
        note_collection = await uow.get_for(NoteCollection).load_by_parent(
            owner_workspace_ref_id
        )

        doc = Doc.new_doc(
            ctx=context.domain_context,
            doc_collection_ref_id=doc_collection.ref_id,
            parent_dir_ref_id=args.parent_dir_ref_id,
            idempotency_key=args.idempotency_key,
            name=args.name,
        )
        doc, newly_created = await uow.get(DocRepository).create_if_not_exists(doc)

        if newly_created:
            await progress_reporter.mark_created(doc)
            await self.grant_access_after_create(
                context.domain_context, uow, owner_ref_id, doc
            )
            await ReplicateDirHierarchyRightsService().replicate_for_entity(
                context.domain_context, uow, doc
            )
        else:
            doc = await self.load_entity(uow, context.user.ref_id, Doc, doc.ref_id)
            await progress_reporter.mark_updated(doc)

        if newly_created:
            note = Note.new_note(
                ctx=context.domain_context,
                note_collection_ref_id=note_collection.ref_id,
                owner=EntityLink.std(NamedEntityTag.DOC.value, doc.ref_id),
                content=args.content,
            )
            note = await uow.get_for(Note).create(note)
        else:
            note = await uow.get(NoteRepository).load_for_owner(
                EntityLink.std(NamedEntityTag.DOC.value, doc.ref_id),
            )
            note = note.update(
                ctx=context.domain_context,
                content=UpdateAction.change_to(args.content),
            )
            note = await uow.get_for(Note).save(note)

        return DocCreateResult(new_doc=doc, new_note=note)
