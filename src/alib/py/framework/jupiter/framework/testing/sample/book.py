"""A book on a shelf."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    IsRefId,
    LeafEntity,
    OwnsAtMostOne,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.record import ContainsManyRecords
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample.dimensions import Dimensions
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.update_action import UpdateAction


@entity("Shelf")
class Book(LeafEntity):
    """A book."""

    shelf: ParentLink
    name: BookName
    genre: Genre
    isbn: Isbn | None
    pages: int
    dimensions: Dimensions

    reviews = ContainsManyRecords(Review, book_ref_id=IsRefId())
    bookmark = OwnsAtMostOne(Bookmark, book_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_book(
        ctx: DomainContext,
        shelf_ref_id: EntityId,
        name: BookName,
        genre: Genre,
        isbn: Isbn | None,
        pages: int,
        dimensions: Dimensions,
    ) -> "Book":
        """Create a book."""
        if pages <= 0:
            raise InputValidationError("A book has at least one page")
        return Book._create(
            ctx,
            shelf=ParentLink(shelf_ref_id),
            name=name,
            genre=genre,
            isbn=isbn,
            pages=pages,
            dimensions=dimensions,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        name: UpdateAction[BookName],
        genre: UpdateAction[Genre],
    ) -> "Book":
        """Change the book's name or genre."""
        return self._new_version(
            ctx,
            name=name.or_else(self.name),
            genre=genre.or_else(self.genre),
        )
