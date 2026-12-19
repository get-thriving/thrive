"""Builders for the sample domain, for the framework's own tests."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.dimensions import Dimensions
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.testing.sample_context import sample_ctx


def a_book(
    ref_id: str | None = "1",
    name: str = "Dune",
    shelf_ref_id: str = "1",
    genre: Genre = Genre.FICTION,
    isbn: str | None = "9780441013593",
    pages: int = 412,
    at: Timestamp = DEFAULT_TEST_TIME,
) -> Book:
    """A book, saved with the given id unless that is None."""
    book = Book.new_book(
        sample_ctx(at),
        EntityId(shelf_ref_id),
        BookName(name),
        genre,
        Isbn(isbn) if isbn is not None else None,
        pages,
        Dimensions(108, 174),
    )
    return book.assign_ref_id(EntityId(ref_id)) if ref_id is not None else book
