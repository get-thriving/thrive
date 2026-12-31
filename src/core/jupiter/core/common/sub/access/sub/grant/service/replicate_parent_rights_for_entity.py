"""Service for replicating a parent's access rights onto a child entity."""

from typing import Final, cast

from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.root import AccessDomainRepository
from jupiter.core.common.sub.access.shareable import (
    ALLOWED_SHARED_ACCESS_OWNER_TYPES,
)
from jupiter.core.common.sub.access.sub.grant.root import (
    AccessGrant,
    AccessGrantRepository,
)
from jupiter.core.common.sub.access.sub.grant.service.find_shareable_owns_parents import (
    FindShareableOwnsParentsService,
)
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.sub.status.root import (
    AccessStatus,
    AccessStatusRepository,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.concepts.registry import ConceptRegistry
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import CrownEntity, LeafSupportEntity
from jupiter.framework.storage.repository import DomainUnitOfWork


class ReplicateParentRightsForEntityService:
    """Replicate the access rights of shared ancestors onto a child entity."""

    _concept_registry: Final[ConceptRegistry]

    def __init__(self, concept_registry: ConceptRegistry) -> None:
        """Constructor."""
        self._concept_registry = concept_registry

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        entity: CrownEntity,
    ) -> None:
        """Walk shareable parents, inheriting each ancestor's grants for the entity."""
        if issubclass(entity.__class__, LeafSupportEntity):
            raise ValueError(
                f"Cannot replicate access rights: entity {entity.__class__.__name__} "
                "is a leaf-support entity, not a shareable crown entity"
            )

        child_type = entity.__class__.__name__
        if child_type not in ALLOWED_SHARED_ACCESS_OWNER_TYPES:
            return

        access_domain = await uow.get(AccessDomainRepository).load_the_access_domain()
        child_link = EntityLink.std(child_type, entity.ref_id)

        # The shareable ancestors, closest first, then the shareable entities that
        # own this one through a link other than its parent.
        sources: list[EntityLink] = []
        current: CrownEntity = entity
        while (
            parent_type_name := current.__class__.parent_type_name()
        ) in ALLOWED_SHARED_ACCESS_OWNER_TYPES:
            sources.append(EntityLink.std(parent_type_name, current.parent_ref_id))
            # Every shareable type is a crown entity, which shareable.test.py checks.
            parent_type = cast(
                type[CrownEntity],
                self._concept_registry.get_entity_by_name(parent_type_name),
            )
            current = await uow.get_for(parent_type).load_by_id(current.parent_ref_id)
        sources.extend(
            FindShareableOwnsParentsService(self._concept_registry).find_for_entity(
                entity
            )
        )

        # A child only ever has one effective status per user, so the first
        # source that grants a user access wins. Ownership is not inherited.
        grants_by_user: dict[EntityId, AccessGrant] = {}
        grant_repository = uow.get(AccessGrantRepository)
        for source in sources:
            for grant in await grant_repository.find_all_for_entity(source):
                if grant.access_level != AccessLevel.OWNER:
                    grants_by_user.setdefault(grant.user_ref_id, grant)

        for grant in grants_by_user.values():
            await uow.get(AccessStatusRepository).upsert(
                AccessStatus.new_access_status(
                    ctx,
                    access_domain.ref_id,
                    entity=child_link,
                    user_ref_id=grant.user_ref_id,
                    access_level=grant.access_level,
                    reason=AccessStatusReason.INHERITED,
                    access_grant_ref_id=grant.ref_id,
                )
            )
