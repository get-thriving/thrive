"""The arguments and result of shelving a book."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.isbn import Isbn
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class ShelveBookArgs(UseCaseArgsBase):
    """Shelve book args."""

    name: BookName
    genre: Genre
    isbn: Isbn | None
    pages: int
    keywords: list[str]


@use_case_result
class ShelveBookResult(UseCaseResultBase):
    """Shelve book result."""

    ref_id: EntityId
    name: BookName
    isbn: Isbn | None
