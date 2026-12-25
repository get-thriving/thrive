"""Service for finding who owns a new entity because they own what it is made in."""

from typing import Final

from jupiter.core.common.sub.access.shareable import ALLOWED_SHARED_ACCESS_OWNER_TYPES
from jupiter.core.common.sub.access.sub.grant.service.find_shareable_owns_parents import (
    FindShareableOwnsParentsService,
)
from jupiter.core.common.sub.access.sub.status.service.owner_user_ref_ids_for_entities import (
    OwnerUserRefIdsForEntitiesService,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.concepts.registry import ConceptRegistry
from jupiter.framework.entity import CrownEntity
from jupiter.framework.storage.repository import DomainUnitOfWork


class FindInheritedOwnerService:
    """Find the owner of the closest shareable ancestor of an entity.

    An entity made inside a shared one (an item in a smart list, an entry of a
    metric, an event in a schedule stream) belongs to whoever owns what it was
    made in, not to the collaborator who made it. See ADR 0011.
    """

    _concept_registry: Final[ConceptRegistry]

    def __init__(self, concept_registry: ConceptRegistry) -> None:
        """Constructor."""
        self._concept_registry = concept_registry

    async def do_it(
        self, uow: DomainUnitOfWork, entity: CrownEntity
    ) -> EntityId | None:
        """The user that owns the closest shareable ancestor, if there is one.

        The parent walk comes first, as in ``ReplicateParentRightsForEntityService``,
        then the shareable entities that own the entity through a link other than
        its parent.
        """
        # Every shareable entity is given an owner when it is made, so the closest
        # shareable parent, or owner by another link, is the one.
        parent_type_name = entity.__class__.parent_type_name()
        if parent_type_name in ALLOWED_SHARED_ACCESS_OWNER_TYPES:
            return await self._owner_of(
                uow, EntityLink.std(parent_type_name, entity.parent_ref_id)
            )

        owns_parents = FindShareableOwnsParentsService(
            self._concept_registry
        ).find_for_entity(entity)
        if owns_parents:
            return await self._owner_of(uow, owns_parents[0])

        return None

    async def _owner_of(self, uow: DomainUnitOfWork, entity: EntityLink) -> EntityId:
        owners = await OwnerUserRefIdsForEntitiesService().do_it(uow, [entity])
        return owners[entity.ref_id]
