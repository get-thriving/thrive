"""A display in a room of a library."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    LeafEntity,
    ParentLink,
    create_entity_action,
    entity,
)


@entity("Room")
class Display(LeafEntity):
    """A display, which a room contains."""

    room: ParentLink

    @staticmethod
    @create_entity_action
    def new_display(
        ctx: DomainContext, room_ref_id: EntityId, name: EntityName
    ) -> "Display":
        """Create a display."""
        return Display._create(ctx, room=ParentLink(room_ref_id), name=name)
