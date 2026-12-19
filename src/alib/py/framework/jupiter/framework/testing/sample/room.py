"""A room of a library, which can be in another room."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    LeafEntity,
    ParentLink,
    create_entity_action,
    entity,
)


@entity("Library")
class Room(LeafEntity):
    """A room, in the library or in another of its rooms."""

    library: ParentLink
    inside_ref_id: EntityId | None

    @classmethod
    def nested_under(cls) -> str | None:
        """A room is in another room, or in none."""
        return "inside_ref_id"

    @staticmethod
    @create_entity_action
    def new_room(
        ctx: DomainContext,
        library_ref_id: EntityId,
        name: EntityName,
        inside_ref_id: EntityId | None,
    ) -> "Room":
        """Create a room."""
        return Room._create(
            ctx,
            library=ParentLink(library_ref_id),
            name=name,
            inside_ref_id=inside_ref_id,
        )
