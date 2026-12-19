"""Tests for the generic remover of everything that grows from a root."""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.utils.generic_root_remover import generic_root_remover


async def test_the_crowns_go_and_the_root_and_trunks_stay(
    sample_world: AnySampleWorld,
) -> None:
    """With what the crowns own and their records."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    await sample_world.new_bookmark(book)
    await sample_world.new_review(book, "ana")
    hall = await sample_world.new_room(shelf, "Hall")
    await sample_world.new_room(shelf, "East", inside=hall)
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_root_remover(
            sample_ctx(), uow, reporter, Library, shelf.parent_ref_id
        )

    assert await sample_world.left() == {
        "library": 1,
        "shelf": 1,
        "book": 0,
        "bookmark": 0,
        "room": 0,
        "review": 0,
    }
    assert {e.name.the_name for e in reporter.removed_entities} == {
        "Dune",
        "Hall",
        "East",
    }


async def test_a_root_that_is_not_there_has_nothing_to_remove(
    sample_world: AnySampleWorld,
) -> None:
    """Nothing happens."""
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_root_remover(sample_ctx(), uow, reporter, Library, EntityId("9"))

    assert list(reporter.removed_entities) == []
