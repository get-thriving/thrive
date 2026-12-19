"""Tests for the generic creator."""

from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.testing.sample.bookmark import Bookmark
from jupiter.framework.testing.sample_builders import a_book
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.utils.generic_creator import generic_creator


async def test_an_entity_is_created_and_reported(sample_world: AnySampleWorld) -> None:
    """With the id the storage gave it."""
    shelf = await sample_world.new_shelf()
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        book = await generic_creator(
            uow, reporter, a_book(None, shelf_ref_id=shelf.ref_id.the_id)
        )

    assert list(reporter.created_entities) == [book]
    assert (await sample_world.left())["book"] == 1


async def test_a_support_entity_is_created_but_not_reported(
    sample_world: AnySampleWorld,
) -> None:
    """It shows as part of what it supports."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    reporter = NoOpProgressReporter()

    async with sample_world.uow() as uow:
        await generic_creator(
            uow,
            reporter,
            Bookmark.new_bookmark(sample_ctx(), shelf.ref_id, book.ref_id, 12),
        )

    assert list(reporter.created_entities) == []
    assert (await sample_world.left())["bookmark"] == 1
