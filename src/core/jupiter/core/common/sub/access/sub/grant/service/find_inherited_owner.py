"""Service for finding who owns a new entity because they own what it is made in."""

from typing import Final, cast

from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.shareable import ALLOWED_SHARED_ACCESS_OWNER_TYPES
from jupiter.core.common.sub.access.sub.grant.root import AccessGrantRepository
from jupiter.core.common.sub.access.sub.grant.service.find_shareable_owns_parents import (
    FindShareableOwnsParentsService,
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
        current: CrownEntity = entity
        while True:
            parent_type_name = current.__class__.parent_type_name()
            if parent_type_name not in ALLOWED_SHARED_ACCESS_OWNER_TYPES:
                break
            parent_ref_id = current.parent_ref_id
            owner = await self._owner_of(
                uow, EntityLink.std(parent_type_name, parent_ref_id)
            )
            if owner is not None:
                return owner
            # Every shareable type is a crown entity, which shareable.test.py checks.
            parent_type = cast(
                type[CrownEntity],
                self._concept_registry.get_entity_by_name(parent_type_name),
            )
            current = await uow.get_for(parent_type).load_by_id(parent_ref_id)

        for owns_parent in FindShareableOwnsParentsService(
            self._concept_registry
        ).find_for_entity(entity):
            owner = await self._owner_of(uow, owns_parent)
            if owner is not None:
                return owner

        return None

    async def _owner_of(
        self, uow: DomainUnitOfWork, entity: EntityLink
    ) -> EntityId | None:
        grants = await uow.get(AccessGrantRepository).find_all_for_entity(entity)
        for grant in grants:
            if grant.access_level == AccessLevel.OWNER:
                return grant.user_ref_id
        return None
