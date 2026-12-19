"""A review of a book."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import ParentLink
from jupiter.framework.record import Record, create_record_action, record


@record("Book")
class Review(Record):
    """What one reader thought of a book, kept by the reader's name."""

    book: ParentLink
    reader: str
    stars: int

    @staticmethod
    @create_record_action
    def new_review(
        ctx: DomainContext, book_ref_id: EntityId, reader: str, stars: int
    ) -> "Review":
        """Create a review."""
        return Review._create(
            ctx, book=ParentLink(book_ref_id), reader=reader, stars=stars
        )

    def restar(self, ctx: DomainContext, stars: int) -> "Review":
        """Change how many stars the reader gives."""
        return self._new_version(ctx, stars=stars)

    @property
    def raw_key(self) -> object:
        """A review is found by its book and its reader."""
        return (self.book.ref_id, self.reader)
