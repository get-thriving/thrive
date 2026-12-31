"""Tests for the generic archiver of crown entities."""

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import IsRefId, OwnsMany, OwnsOne
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing.sample.archival_reason import ArchivalReason
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


async def test_an_entity_and_what_it_owns_are_archived(
    sample_world: AnySampleWorld,
) -> None:
    """Only the entity is reported: what it owns is support."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    bookmark = await sample_world.new_bookmark(book)
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_crown_archiver(
            sample_ctx(), uow, reporter, Book, book.ref_id, ArchivalReason.WORN_OUT
        )

    async with sample_world.uow() as uow:
        archived_book = await uow.get_for(Book).load_by_id(
            book.ref_id, allow_archived=True
        )
        archived_bookmark = await uow.get_for(Bookmark).load_by_id(
            bookmark.ref_id, allow_archived=True
        )
    assert archived_book.archived
    assert archived_book.archival_reason == ArchivalReason.WORN_OUT.value
    assert archived_bookmark.archived
    assert [e.ref_id for e in reporter.updated_entities] == [book.ref_id]


async def test_an_archived_entity_is_left_alone(sample_world: AnySampleWorld) -> None:
    """Archiving again changes and reports nothing."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    async with sample_world.uow() as uow:
        await uow.get_for(Book).save(
            book.mark_archived(sample_ctx(), ArchivalReason.CLOSED)
        )
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_crown_archiver(
            sample_ctx(), uow, reporter, Book, book.ref_id, ArchivalReason.WORN_OUT
        )

    async with sample_world.uow() as uow:
        again = await uow.get_for(Book).load_by_id(book.ref_id, allow_archived=True)
    assert again.archival_reason == ArchivalReason.CLOSED.value
    assert list(reporter.updated_entities) == []


async def test_an_entity_that_is_not_there_cannot_be_archived(
    sample_world: AnySampleWorld,
) -> None:
    """Unlike removal, which does nothing."""
    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await generic_crown_archiver(
                sample_ctx(),
                uow,
                NoOpProgressReporter(),
                Book,
                EntityId("404"),
                ArchivalReason.CLOSED,
            )


async def test_an_entity_owning_what_is_not_a_crown_is_refused(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A crown owns only crowns: the entity is defined wrong."""
    monkeypatch.setattr(
        Book, "bookmark", OwnsMany(LibraryCard, library_ref_id=IsRefId())
    )
    book = await sample_world.new_book(await sample_world.new_shelf())

    async with sample_world.uow() as uow:
        with pytest.raises(Exception, match="owns an non-crown entity"):
            await generic_crown_archiver(
                sample_ctx(),
                uow,
                NoOpProgressReporter(),
                Book,
                book.ref_id,
                ArchivalReason.CLOSED,
            )


async def test_an_entity_missing_what_it_must_own_cannot_be_archived(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A book that must have its bookmark, and has none."""
    monkeypatch.setattr(Book, "bookmark", OwnsOne(Bookmark, book_ref_id=IsRefId()))
    book = await sample_world.new_book(await sample_world.new_shelf())

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError, match="Could not find Bookmark"):
            await generic_crown_archiver(
                sample_ctx(),
                uow,
                NoOpProgressReporter(),
                Book,
                book.ref_id,
                ArchivalReason.CLOSED,
            )


async def test_an_entity_not_safe_to_archive_stays_but_what_it_owns_goes(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It is not reported either."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    bookmark = await sample_world.new_bookmark(book)
    monkeypatch.setattr(Book, "is_safe_to_archive", property(lambda _: False))
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_crown_archiver(
            sample_ctx(), uow, reporter, Book, book.ref_id, ArchivalReason.WORN_OUT
        )

    async with sample_world.uow() as uow:
        kept = await uow.get_for(Book).load_by_id(book.ref_id, allow_archived=True)
        archived_bookmark = await uow.get_for(Bookmark).load_by_id(
            bookmark.ref_id, allow_archived=True
        )
    assert not kept.archived
    assert archived_bookmark.archived
    assert list(reporter.updated_entities) == []
