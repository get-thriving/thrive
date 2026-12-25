"""A bookmark, which supports a book."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    LeafSupportEntity,
    ParentLink,
    create_entity_action,
    entity,
)


@entity("Shelf")
class Bookmark(LeafSupportEntity):
    """Where a reader stopped in a book: kept on the shelf, owned by the book."""

    shelf: ParentLink
    book_ref_id: EntityId
    page: int

    @staticmethod
    @create_entity_action
    def new_bookmark(
        ctx: DomainContext, shelf_ref_id: EntityId, book_ref_id: EntityId, page: int
    ) -> "Bookmark":
        """Create a bookmark."""
        return Bookmark._create(
            ctx,
            shelf=ParentLink(shelf_ref_id),
            name=EntityName(f"Page {page}"),
            book_ref_id=book_ref_id,
            page=page,
        )
