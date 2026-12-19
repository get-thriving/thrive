"""Tests for the storage interfaces."""

from collections.abc import Iterable
from typing import TypeVar

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import EntityLinkFilterCompiled
from jupiter.framework.entity_indexing_summary import EntityIndexingSummary
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
    LeafEntityRepository,
    StubEntityAlreadyExistsError,
    StubEntityNotFoundError,
    TrunkEntityAlreadyExistsError,
    TrunkEntityNotFoundError,
)
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample_builders import a_book
from jupiter.framework.value import EnumValue

_ReasonT = TypeVar("_ReasonT", bound=EnumValue)


class _OneBook(LeafEntityRepository[Book]):
    """A repository that holds one book, and remembers what it was asked."""

    def __init__(self, book: Book) -> None:
        self._book = book
        self.asked: list[object] = []

    async def create(self, entity: Book) -> Book:
        raise NotImplementedError

    async def save(self, entity: Book) -> Book:
        raise NotImplementedError

    async def remove(self, ctx: DomainContext, ref_id: EntityId) -> Book:
        raise NotImplementedError

    async def load_by_id(
        self,
        ref_id: EntityId,
        allow_archived: bool | _ReasonT | list[_ReasonT] = False,
    ) -> Book:
        self.asked.append(allow_archived)
        if ref_id != self._book.ref_id:
            raise EntityNotFoundError(f"No book {ref_id}")
        return self._book

    async def find_summary(
        self,
        parent_ref_id: EntityId | None = None,
        allow_archived: bool | _ReasonT | list[_ReasonT] = False,
        filter_ref_ids: Iterable[EntityId] | None = None,
    ) -> list[EntityIndexingSummary]:
        raise NotImplementedError

    async def find_all(
        self,
        parent_ref_id: EntityId,
        allow_archived: bool | _ReasonT | list[_ReasonT] = False,
        filter_ref_ids: Iterable[EntityId] | None = None,
    ) -> list[Book]:
        raise NotImplementedError

    async def find_all_generic(
        self,
        *,
        parent_ref_id: EntityId | None = None,
        allow_archived: bool | _ReasonT | list[_ReasonT] = False,
        **kwargs: EntityLinkFilterCompiled,
    ) -> list[Book]:
        raise NotImplementedError


async def test_an_optional_load_finds_what_is_there() -> None:
    """And passes on whether archived entities may be loaded."""
    book = a_book("1")
    repository = _OneBook(book)

    assert await repository.load_optional_by_id(EntityId("1"), True) is book
    assert repository.asked == [True]


async def test_an_optional_load_of_what_is_not_there_is_nothing() -> None:
    """Instead of the not-found error."""
    assert await _OneBook(a_book("1")).load_optional_by_id(EntityId("2")) is None


@pytest.mark.parametrize(
    ("specific", "general"),
    [
        (TrunkEntityAlreadyExistsError, EntityAlreadyExistsError),
        (TrunkEntityNotFoundError, EntityNotFoundError),
        (StubEntityAlreadyExistsError, EntityAlreadyExistsError),
        (StubEntityNotFoundError, EntityNotFoundError),
    ],
)
def test_specific_errors_are_caught_as_the_general_ones(
    specific: type[Exception], general: type[Exception]
) -> None:
    """Code that catches not-found catches each kind of it."""
    assert issubclass(specific, general)
