"""A room of a library, which can be in another room."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    BranchEntity,
    ContainsMany,
    IsOneOfRefId,
    IsRefId,
    ParentLink,
    RefsMany,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.testing.sample.display import Display


@entity("Library")
class Room(BranchEntity):
    """A room, in the library or in another of its rooms."""

    library: ParentLink
    inside_ref_id: EntityId | None
    featured_display_ref_ids: list[EntityId]

    displays = ContainsMany(Display, room_ref_id=IsRefId())
    # Displays shown off at the door, by their ids: peers, not owned.
    featured = RefsMany(Display, ref_id=IsOneOfRefId("featured_display_ref_ids"))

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
            featured_display_ref_ids=[],
        )

    @update_entity_action
    def feature(self, ctx: DomainContext, display_ref_ids: list[EntityId]) -> "Room":
        """Show these displays off at the door."""
        return self._new_version(ctx, featured_display_ref_ids=display_ref_ids)
