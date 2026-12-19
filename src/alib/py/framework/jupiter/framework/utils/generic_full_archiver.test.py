"""Tests for the generic archiver of everything under a root."""

import pytest
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing.sample.archival_reason import ArchivalReason
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.library import Library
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
