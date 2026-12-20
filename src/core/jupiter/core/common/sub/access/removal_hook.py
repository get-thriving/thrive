"""An entity that is removed takes its access with it."""

from jupiter.core.common.sub.access.sub.grant.root import (
    AccessGrant,
    AccessGrantRepository,
)
from jupiter.core.common.sub.access.sub.invite.root import (
    AccessInvite,
    AccessInviteRepository,
)
from jupiter.core.common.sub.access.sub.request.root import (
    AccessRequest,
    AccessRequestRepository,
)
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import CrownEntity, Entity, LeafSupportEntity
from jupiter.framework.storage.removal_hook import RemovalHook
from jupiter.framework.storage.repository import DomainUnitOfWork


class AccessRemovalHook(RemovalHook):
    """Remove the grants, statuses, invites and requests of a removed entity.

    Access is only ever given on crown entities that are not leaf support
    entities (see ``GrantRightsToUserService``), and the access rows are leaf
    support entities themselves, so their own removal does nothing here.
    """

    async def entity_removed(
        self, ctx: DomainContext, uow: DomainUnitOfWork, entity: Entity
    ) -> None:
        """Remove what gave or asked for access to the entity."""
        if not isinstance(entity, CrownEntity) or isinstance(entity, LeafSupportEntity):
            return
        link = EntityLink.std(type(entity).__name__, entity.ref_id)

        statuses = uow.get(AccessStatusRepository)
        for status in await statuses.find_all_for_entity(link):
            await statuses.remove(status.raw_key)

        grants = await uow.get(AccessGrantRepository).find_all_for_entity(
            link, allow_archived=True
        )
        if grants:
            invites = await uow.get(AccessInviteRepository).find_all_for_grants(
                [grant.ref_id for grant in grants], allow_archived=True
            )
            for invite in invites:
                await uow.get_for(AccessInvite).remove(ctx, invite.ref_id)
        for grant in grants:
            await uow.get_for(AccessGrant).remove(ctx, grant.ref_id)

        requests = await uow.get(AccessRequestRepository).find_all_for_entity(
            link, allow_archived=True
        )
        for request in requests:
            await uow.get_for(AccessRequest).remove(ctx, request.ref_id)
