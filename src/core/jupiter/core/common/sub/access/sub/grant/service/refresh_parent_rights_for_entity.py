"""Service for giving a moved entity the rights of the shared entity it moved into."""

from typing import Final, cast

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.root import AccessDomainRepository
from jupiter.core.common.sub.access.sub.grant.root import (
    AccessGrant,
    AccessGrantRepository,
)
from jupiter.core.common.sub.access.sub.grant.service.find_inherited_owner import (
    FindInheritedOwnerService,
)
from jupiter.core.common.sub.access.sub.grant.service.grant_rights_to_user import (
    GrantRightsToUserService,
)
from jupiter.core.common.sub.access.sub.grant.service.replicate_parent_rights_for_entity import (
    ReplicateParentRightsForEntityService,
)
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.sub.status.root import (
    AccessStatus,
    AccessStatusRepository,
)
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.concepts.registry import ConceptRegistry
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import CrownEntity
from jupiter.framework.storage.repository import DomainUnitOfWork


class RefreshParentRightsForEntityService:
    """Work out an entity's rights again after it moved to another parent.

    A schedule event moved to another stream, say. As when it is made there
    (ADR 0011), the owner of the shared entity it is now in owns it, whoever
    owned it before keeps only what that shared entity gives them, and the access
    it inherited from where it was is replaced by what it inherits from where it
    is. Grants made on the entity itself stay.
    """

    _concept_registry: Final[ConceptRegistry]

    def __init__(self, concept_registry: ConceptRegistry) -> None:
        """Constructor."""
        self._concept_registry = concept_registry

    async def do_it(
        self, ctx: DomainContext, uow: DomainUnitOfWork, entity: CrownEntity
    ) -> None:
        """Hand the entity to its new owner, then inherit from its new parents."""
        entity_link = EntityLink.std(entity.__class__.__name__, entity.ref_id)
        grant_repository = uow.get(AccessGrantRepository)
        status_repository = uow.get(AccessStatusRepository)

        new_owner = await FindInheritedOwnerService(self._concept_registry).do_it(
            uow, entity
        )
        # It has moved into something shared, which has an owner.
        assert new_owner is not None
        grants = await grant_repository.find_all_for_entity(entity_link)
        old_owner_grants = [
            grant
            for grant in grants
            if grant.access_level == AccessLevel.OWNER
            and grant.user_ref_id != new_owner
        ]
        if old_owner_grants:
            await GrantRightsToUserService(self._concept_registry).do_it(
                ctx, uow, entity_link, new_owner, AccessLevel.OWNER
            )
            for grant in old_owner_grants:
                await uow.get_for(AccessGrant).save(
                    grant.mark_archived(ctx, JupiterArchivalReason.USER)
                )
                # An owner's grant comes with their status.
                status = cast(
                    AccessStatus,
                    await status_repository.load_optional_for_entity_and_user(
                        entity_link, grant.user_ref_id
                    ),
                )
                await status_repository.remove(status.raw_key)

        for status in await status_repository.find_all_for_entity(entity_link):
            if status.reason == AccessStatusReason.INHERITED:
                await status_repository.remove(status.raw_key)

        await ReplicateParentRightsForEntityService(self._concept_registry).do_it(
            ctx, uow, entity
        )

        # What is granted on the entity itself wins over what it inherits, as
        # when it is made.
        access_domain = await uow.get(AccessDomainRepository).load_the_access_domain()
        for grant in await grant_repository.find_all_for_entity(entity_link):
            await status_repository.upsert(
                AccessStatus.new_access_status(
                    ctx,
                    access_domain.ref_id,
                    entity=entity_link,
                    user_ref_id=grant.user_ref_id,
                    access_level=grant.access_level,
                    reason=AccessStatusReason.GRANT,
                    access_grant_ref_id=grant.ref_id,
                )
            )
