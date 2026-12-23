"""Service for listing users with reader access to a resource."""

from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
from jupiter.core.apps.working_mem.collection import WorkingMemCollection
from jupiter.core.apps.working_mem.root import WorkingMem
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkNotFoundError,
    UserWorkspaceLinkRepository,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork


class ReaderUserRefIdsForEntityService:
    """List users who have at least reader access to an entity."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        entity: EntityLink,
    ) -> list[EntityId]:
        """Return user ref ids with reader-or-better access from ACL status rows.

        Some entities have no access rows of their own, and are read through
        what they belong to: a big plan's milestone by whoever reads the big
        plan, a workspace's working memory by the user of the workspace.
        """
        if entity.the_type == NamedEntityTag.BIG_PLAN_MILESTONE.value:
            milestone = await uow.get_for(BigPlanMilestone).load_by_id(
                entity.ref_id, allow_archived=True
            )
            entity = EntityLink.std(
                NamedEntityTag.BIG_PLAN.value, milestone.big_plan.ref_id
            )
        elif entity.the_type == NamedEntityTag.WORKING_MEM.value:
            working_mem = await uow.get_for(WorkingMem).load_by_id(
                entity.ref_id, allow_archived=True
            )
            collection = await uow.get_for(WorkingMemCollection).load_by_id(
                working_mem.working_mem_collection.ref_id, allow_archived=True
            )
            try:
                link = await uow.get(UserWorkspaceLinkRepository).load_by_workspace(
                    collection.workspace.ref_id
                )
            except UserWorkspaceLinkNotFoundError:
                return []
            return [link.user_ref_id]

        statuses = await uow.get(AccessStatusRepository).find_all_for_entity(
            entity,
        )
        return [
            status.user_ref_id
            for status in statuses
            if status.access_level.allows(AccessLevel.READER)
        ]
