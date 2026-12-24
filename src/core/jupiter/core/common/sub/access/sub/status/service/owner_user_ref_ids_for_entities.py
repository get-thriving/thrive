"""Service for resolving owner user ref ids for entities."""

from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork


class OwnerUserRefIdsForEntitiesService:
    """Map entities to their owner user ref ids."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        entities: list[EntityLink],
    ) -> dict[EntityId, EntityId]:
        """Return a map from entity ref id to owner user ref id.

        The entities must be of one kind, as a ref id names an entity only
        within its kind. For entities of several kinds, use `by_link`.
        """
        kinds = {entity.the_type for entity in entities}
        if len(kinds) > 1:
            raise ValueError(
                f"Entities of several kinds ({', '.join(sorted(kinds))}) "
                "can't be told apart by their ref ids"
            )
        owners_by_link = await self.by_link(uow, entities)
        return {link.ref_id: owner for link, owner in owners_by_link.items()}

    async def by_link(
        self,
        uow: DomainUnitOfWork,
        entities: list[EntityLink],
    ) -> dict[EntityLink, EntityId]:
        """Return a map from each entity, as given, to its owner user ref id."""
        if not entities:
            return {}
        statuses = await uow.get(AccessStatusRepository).find_all_for_entities(entities)
        owners_by_kind_and_ref_id = {
            (status.entity.the_type, status.entity.ref_id): status.user_ref_id
            for status in statuses
            if status.access_level == AccessLevel.OWNER
        }
        return {
            entity: owners_by_kind_and_ref_id[(entity.the_type, entity.ref_id)]
            for entity in entities
            if (entity.the_type, entity.ref_id) in owners_by_kind_and_ref_id
        }
