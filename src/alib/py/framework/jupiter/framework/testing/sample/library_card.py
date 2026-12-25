"""The card of a library: a stub, at most one for each library."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ParentLink,
    StubEntity,
    create_entity_action,
    entity,
    update_entity_action,
)


@entity("Library")
class LibraryCard(StubEntity):
    """The card a library gives out, by its number."""

    library: ParentLink
    number: int

    @staticmethod
    @create_entity_action
    def new_library_card(
        ctx: DomainContext, library_ref_id: EntityId, number: int
    ) -> "LibraryCard":
        """Create a library's card."""
        return LibraryCard._create(
            ctx, library=ParentLink(library_ref_id), number=number
        )

    @update_entity_action
    def renumber(self, ctx: DomainContext, number: int) -> "LibraryCard":
        """Give the card another number."""
        return self._new_version(ctx, number=number)
