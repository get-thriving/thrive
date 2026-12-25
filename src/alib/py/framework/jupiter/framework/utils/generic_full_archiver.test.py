"""Tests for the generic archiver of everything under a root."""

import pytest
from jupiter.framework.entity import (
    ContainsAtMostOne,
    ContainsMany,
    ContainsOne,
    IsRefId,
)
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing.sample.archival_reason import ArchivalReason
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.utils.generic_full_archiver import generic_full_archiver


async def test_everything_under_a_root_is_archived(
    sample_world: AnySampleWorld,
) -> None:
    """Trunks and crowns are archived, and records removed."""
    shelf = await sample_world.new_shelf()
    library_ref_id = shelf.parent_ref_id
    book = await sample_world.new_book(shelf)
    await sample_world.new_review(book, "ana")
    hall = await sample_world.new_room(shelf, "Hall")

    async with sample_world.uow() as uow:
        await generic_full_archiver(
            sample_ctx(), uow, Library, library_ref_id, ArchivalReason.CLOSED
        )

    async with sample_world.uow() as uow:
        library = await uow.get_for(Library).load_by_id(
            library_ref_id, allow_archived=True
        )
        archived_shelf = await uow.get_for(Shelf).load_by_parent(library_ref_id)
        archived_book = await uow.get_for(Book).load_by_id(
            book.ref_id, allow_archived=True
        )
        archived_hall = await uow.get_for(Room).load_by_id(
            hall.ref_id, allow_archived=True
        )
        reviews = await uow.get_for_record(Review).find_all(book.ref_id)
    assert library.archived
    assert archived_shelf.archived
    assert archived_book.archived
    assert archived_hall.archived
    assert reviews == []


async def test_already_archived_crowns_are_left_alone(
    sample_world: AnySampleWorld,
) -> None:
    """As are their records."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    await sample_world.new_review(book, "ana")
    async with sample_world.uow() as uow:
        await uow.get_for(Book).save(
            book.mark_archived(sample_ctx(), ArchivalReason.WORN_OUT)
        )

    async with sample_world.uow() as uow:
        await generic_full_archiver(
            sample_ctx(), uow, Library, shelf.parent_ref_id, ArchivalReason.CLOSED
        )

    async with sample_world.uow() as uow:
        again = await uow.get_for(Book).load_by_id(book.ref_id, allow_archived=True)
        reviews = await uow.get_for_record(Review).find_all(book.ref_id)
    assert again.archival_reason == ArchivalReason.WORN_OUT.value
    assert len(reviews) == 1


async def test_a_root_missing_a_trunk_it_must_have_cannot_be_archived(
    sample_world: AnySampleWorld,
) -> None:
    """A library always has its shelf."""
    async with sample_world.uow() as uow:
        library = await uow.get_for(Library).create(
            Library.new_library(sample_ctx(), "Ana")
        )

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await generic_full_archiver(
                sample_ctx(), uow, Library, library.ref_id, ArchivalReason.CLOSED
            )


async def test_a_roots_stub_is_archived_too_and_archiving_again_does_nothing(
    sample_world: AnySampleWorld,
) -> None:
    """The library's card is archived with it, once."""
    shelf = await sample_world.new_shelf()
    await sample_world.new_library_card(shelf.parent_ref_id, 7)

    for _ in range(2):
        async with sample_world.uow() as uow:
            await generic_full_archiver(
                sample_ctx(),
                uow,
                Library,
                shelf.parent_ref_id,
                ArchivalReason.CLOSED,
            )

    async with sample_world.uow() as uow:
        card = await uow.get_for(LibraryCard).load_by_parent(shelf.parent_ref_id)
    assert card.archived
    assert card.version == 2


async def test_a_root_may_be_without_a_trunk_it_has_at_most_one_of(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A library whose shelf is optional."""
    monkeypatch.setattr(
        Library, "shelf", ContainsAtMostOne(Shelf, library_ref_id=IsRefId())
    )
    async with sample_world.uow() as uow:
        library = await uow.get_for(Library).create(
            Library.new_library(sample_ctx(), "Ana")
        )

    async with sample_world.uow() as uow:
        await generic_full_archiver(
            sample_ctx(), uow, Library, library.ref_id, ArchivalReason.CLOSED
        )

    async with sample_world.uow() as uow:
        assert (
            await uow.get_for(Library).load_by_id(library.ref_id, allow_archived=True)
        ).archived


async def test_a_root_missing_a_stub_it_must_have_cannot_be_archived(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A library that must have its card, and has none."""
    monkeypatch.setattr(
        Library, "card", ContainsOne(LibraryCard, library_ref_id=IsRefId())
    )
    shelf = await sample_world.new_shelf()

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await generic_full_archiver(
                sample_ctx(),
                uow,
                Library,
                shelf.parent_ref_id,
                ArchivalReason.CLOSED,
            )


async def test_a_root_containing_another_root_is_refused(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The entity is defined wrong."""
    monkeypatch.setattr(Library, "card", ContainsMany(Library, ref_id=IsRefId()))
    shelf = await sample_world.new_shelf()

    async with sample_world.uow() as uow:
        with pytest.raises(Exception, match="Unsupported field type"):
            await generic_full_archiver(
                sample_ctx(),
                uow,
                Library,
                shelf.parent_ref_id,
                ArchivalReason.CLOSED,
            )


async def test_a_crown_not_safe_to_archive_stays(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What is around it is archived all the same."""
    shelf = await sample_world.new_shelf()
    library_ref_id = shelf.parent_ref_id
    book = await sample_world.new_book(shelf)
    monkeypatch.setattr(Book, "is_safe_to_archive", property(lambda _: False))

    async with sample_world.uow() as uow:
        await generic_full_archiver(
            sample_ctx(), uow, Library, library_ref_id, ArchivalReason.CLOSED
        )

    async with sample_world.uow() as uow:
        library = await uow.get_for(Library).load_by_id(
            library_ref_id, allow_archived=True
        )
        kept = await uow.get_for(Book).load_by_id(book.ref_id, allow_archived=True)
    assert library.archived
    assert not kept.archived
