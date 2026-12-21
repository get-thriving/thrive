"""Tests for the generic remover of crown entities."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.display import Display
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample_context import sample_ctx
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
