"""Tests for the generic remover of crown entities."""

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import IsRefId, OwnsMany, OwnsOne
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.record import ContainsManyRecords
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample.display import Display
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_faults import found_twice
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


async def test_an_entity_goes_with_what_it_owns_and_its_records(
    sample_world: AnySampleWorld,
) -> None:
    """Only the entity is reported: what it owns is support."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf, "Dune")
    other = await sample_world.new_book(shelf, "Emma")
    await sample_world.new_bookmark(book)
    await sample_world.new_bookmark(other)
    await sample_world.new_review(book, "ana")
    await sample_world.new_review(other, "bo")
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_crown_remover(sample_ctx(), uow, reporter, Book, book.ref_id)

    assert await sample_world.left() == {
        "library": 1,
        "shelf": 1,
        "book": 1,
        "bookmark": 1,
        "room": 0,
        "review": 1,
    }
    assert [e.ref_id for e in reporter.removed_entities] == [book.ref_id]


async def test_nested_entities_go_first(sample_world: AnySampleWorld) -> None:
    """The deepest first, then the one they were in."""
    shelf = await sample_world.new_shelf()
    hall = await sample_world.new_room(shelf, "Hall")
    east = await sample_world.new_room(shelf, "East", inside=hall)
    attic = await sample_world.new_room(shelf, "Attic", inside=east)
    garden = await sample_world.new_room(shelf, "Garden")
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_crown_remover(sample_ctx(), uow, reporter, Room, hall.ref_id)

    assert [e.ref_id for e in reporter.removed_entities] == [
        attic.ref_id,
        east.ref_id,
        hall.ref_id,
    ]
    async with sample_world.uow() as uow:
        assert [
            r.ref_id for r in await uow.get_for(Room).find_all(shelf.parent_ref_id)
        ] == [garden.ref_id]


async def test_an_entity_goes_with_what_it_contains(
    sample_world: AnySampleWorld,
) -> None:
    """Those of another stay."""
    shelf = await sample_world.new_shelf()
    hall = await sample_world.new_room(shelf, "Hall")
    garden = await sample_world.new_room(shelf, "Garden")
    await sample_world.new_display(hall, "Maps")
    await sample_world.new_display(hall, "Globes")
    kept = await sample_world.new_display(garden, "Statues")
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_crown_remover(sample_ctx(), uow, reporter, Room, hall.ref_id)

    async with sample_world.uow() as uow:
        assert await uow.get_for(Display).find_all_generic(
            parent_ref_id=None, allow_archived=True
        ) == [kept]
    assert len(list(reporter.removed_entities)) == 3


async def test_an_entity_that_is_not_there_is_already_removed(
    sample_world: AnySampleWorld,
) -> None:
    """Nothing happens."""
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_crown_remover(sample_ctx(), uow, reporter, Book, EntityId("404"))

    assert list(reporter.removed_entities) == []


async def test_the_peers_an_entity_names_stay(sample_world: AnySampleWorld) -> None:
    """A room's featured displays are its own, and go with it as such."""
    shelf = await sample_world.new_shelf()
    hall = await sample_world.new_room(shelf, "Hall")
    garden = await sample_world.new_room(shelf, "Garden")
    statues = await sample_world.new_display(garden, "Statues")
    async with sample_world.uow() as uow:
        hall = await uow.get_for(Room).save(
            hall.feature(sample_ctx(), [statues.ref_id])
        )

    async with sample_world.uow() as uow:
        await generic_crown_remover(
            sample_ctx(), uow, NoOpProgressReporter(), Room, hall.ref_id
        )

    async with sample_world.uow() as uow:
        assert await uow.get_for(Display).find_all_generic(
            parent_ref_id=None, allow_archived=True
        ) == [statues]


async def test_an_entity_linking_to_what_is_not_a_crown_is_refused(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A crown owns only crowns: the entity is defined wrong."""
    monkeypatch.setattr(
        Book, "bookmark", OwnsMany(LibraryCard, library_ref_id=IsRefId())
    )
    book = await sample_world.new_book(await sample_world.new_shelf())

    async with sample_world.uow() as uow:
        with pytest.raises(Exception, match="links to non-crown"):
            await generic_crown_remover(
                sample_ctx(), uow, NoOpProgressReporter(), Book, book.ref_id
            )


async def test_an_entity_with_a_record_link_to_what_is_not_a_record_is_refused(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The entity is defined wrong."""
    monkeypatch.setattr(
        Book,
        "reviews",
        ContainsManyRecords(Bookmark, shelf_ref_id=IsRefId()),  # type: ignore[type-var]
    )
    book = await sample_world.new_book(await sample_world.new_shelf())

    async with sample_world.uow() as uow:
        with pytest.raises(Exception, match="record link to non-record"):
            await generic_crown_remover(
                sample_ctx(), uow, NoOpProgressReporter(), Book, book.ref_id
            )


async def test_an_entity_that_must_own_one_already_gone_is_still_removed(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What it owned may have been removed before it."""
    monkeypatch.setattr(Book, "bookmark", OwnsOne(Bookmark, book_ref_id=IsRefId()))
    book = await sample_world.new_book(await sample_world.new_shelf())

    async with sample_world.uow() as uow:
        await generic_crown_remover(
            sample_ctx(), uow, NoOpProgressReporter(), Book, book.ref_id
        )

    assert (await sample_world.left())["book"] == 0


async def test_what_is_gone_by_the_time_it_is_removed_is_skipped(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Records and entities another removal got to first."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    await sample_world.new_review(book, "ana")
    hall = await sample_world.new_room(shelf, "Hall")
    await sample_world.new_display(hall, "Maps")
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        found_twice(monkeypatch, uow.get_for_record(Review), "find_all")
        found_twice(monkeypatch, uow.get_for(Display), "find_all_generic")
        await generic_crown_remover(sample_ctx(), uow, reporter, Book, book.ref_id)
        await generic_crown_remover(sample_ctx(), uow, reporter, Room, hall.ref_id)

    assert await sample_world.left() == {
        "library": 1,
        "shelf": 1,
        "book": 0,
        "bookmark": 0,
        "room": 0,
        "review": 0,
    }
    assert len(list(reporter.removed_entities)) == 3


async def test_an_entity_not_safe_to_archive_stays_but_what_it_owns_goes(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It is neither removed nor reported."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    await sample_world.new_bookmark(book)
    monkeypatch.setattr(Book, "is_safe_to_archive", property(lambda _: False))
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_crown_remover(sample_ctx(), uow, reporter, Book, book.ref_id)

    left = await sample_world.left()
    assert (left["book"], left["bookmark"]) == (1, 0)
    assert list(reporter.removed_entities) == []
