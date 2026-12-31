"""Use case for creating a directory."""

from jupiter.core.app import AppCore
from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.docs.service.replicate_dir_hierarchy_rights import (
    ReplicateDirHierarchyRightsService,
)
from jupiter.core.apps.docs.sub.dir.name import DirName
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.common.sub.access.sub.status.service.owner_user_ref_ids_for_entities import (
    OwnerUserRefIdsForEntitiesService,
)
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
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class DirCreateArgs(JupiterCreateCrownEntityArgs):
    """DirCreate args."""

    name: DirName
    parent_dir_ref_id: EntityId


@use_case_result
class DirCreateResult(UseCaseResultBase):
    """DirCreate result."""

    new_dir: Dir


@mutation_use_case(WorkspaceFeature.DOCS, exclude_component=[AppCore.CLI])
class DirCreateUseCase(JupiterCreateCrownEntityUseCase[DirCreateArgs, DirCreateResult]):
    """Use case for creating a directory."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: DirCreateArgs,
    ) -> DirCreateResult:
        """Execute the command's action."""
        parent_dir = await self.load_entity(
            uow, context.user.ref_id, Dir, args.parent_dir_ref_id
        )

        # A directory belongs with the one it sits in: it is filed in that one's
        # workspace and owned by its owner, whoever of those it is shared with
        # makes it. See ADR 0011.
        owner_workspace_ref_id = await self.find_entity_workspace(uow, parent_dir)
        doc_collection = await uow.get_for(DocCollection).load_by_parent(
            owner_workspace_ref_id
        )
        owners = await OwnerUserRefIdsForEntitiesService().do_it(
            uow, [EntityLink.std(NamedEntityTag.DIR.value, parent_dir.ref_id)]
        )
        owner_ref_id = owners.get(parent_dir.ref_id, context.user.ref_id)

        new_dir = Dir.new_dir(
            ctx=context.domain_context,
            doc_collection_ref_id=doc_collection.ref_id,
            parent_dir_ref_id=parent_dir.ref_id,
            name=args.name,
        )
        new_dir = await self.create_entity(
            context.domain_context,
            uow,
            progress_reporter,
            owner_ref_id,
            new_dir,
        )
        await ReplicateDirHierarchyRightsService().replicate_for_entity(
            context.domain_context, uow, new_dir
        )

        return DirCreateResult(new_dir=new_dir)
