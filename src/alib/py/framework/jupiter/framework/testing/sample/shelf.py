"""The one shelf of a library."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsMany,
    IsRefId,
    ParentLink,
    TrunkEntity,
    create_entity_action,
    entity,
)
from jupiter.framework.testing.sample.book import Book


@entity("Library")
class Shelf(TrunkEntity):
    """The shelf that holds a library's books."""

    library: ParentLink

    books = ContainsMany(Book, shelf_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_shelf(ctx: DomainContext, library_ref_id: EntityId) -> "Shelf":
        """Create a shelf."""
        return Shelf._create(ctx, library=ParentLink(library_ref_id))
