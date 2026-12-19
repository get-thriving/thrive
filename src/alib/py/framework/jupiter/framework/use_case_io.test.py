"""Tests for the inputs and outputs of use cases."""

import dataclasses

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.shelve_book import (
    ShelveBookArgs,
    ShelveBookResult,
)
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseIOBase,
    UseCaseResultBase,
    use_case_result_part,
)


@use_case_result_part
class _ShelfCount(UseCaseResultBase):
    """A part of a bigger result."""

    shelf: str
    count: int


def _args() -> ShelveBookArgs:
    return ShelveBookArgs(
        name=BookName("Dune"),
        genre=Genre.FICTION,
        isbn=None,
        pages=412,
        keywords=["sand"],
    )


def test_args_and_results_are_both_use_case_io() -> None:
    """What goes in and what comes out share a base."""
    assert issubclass(UseCaseArgsBase, UseCaseIOBase)
    assert issubclass(UseCaseResultBase, UseCaseIOBase)


def test_args_are_a_dataclass_compared_by_their_fields() -> None:
    """Two args with the same fields are the same."""
    assert [f.name for f in dataclasses.fields(ShelveBookArgs)] == [
        "name",
        "genre",
        "isbn",
        "pages",
        "keywords",
    ]
    assert _args() == _args()


def test_args_cannot_be_changed() -> None:
    """A use case cannot change what it was asked."""
    with pytest.raises(dataclasses.FrozenInstanceError):
        _args().pages = 1  # type: ignore[misc]


def test_results_and_their_parts_cannot_be_changed() -> None:
    """What a use case gave is what the caller gets."""
    result = ShelveBookResult(ref_id=EntityId("1"), name=BookName("Dune"), isbn=None)
    part = _ShelfCount(shelf="A", count=3)

    with pytest.raises(dataclasses.FrozenInstanceError):
        result.isbn = None  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        part.count = 4  # type: ignore[misc]
