"""Tests for the generic destroyer of everything under a root."""

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.utils.generic_destroyer import generic_destroyer


async def test_everything_under_a_root_goes_with_it(
    sample_world: AnySampleWorld,
) -> None:
    """Trunks, crowns, what they own, their records, and the root itself."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    await sample_world.new_bookmark(book)
    await sample_world.new_review(book, "ana")
    hall = await sample_world.new_room(shelf, "Hall")
    await sample_world.new_room(shelf, "East", inside=hall)
    other = await sample_world.new_shelf("Bo")
    await sample_world.new_book(other)

    async with sample_world.uow() as uow:
        await generic_destroyer(sample_ctx(), uow, Library, shelf.parent_ref_id)

    assert await sample_world.left() == {
        "library": 1,
        "shelf": 1,
        "book": 1,
        "bookmark": 0,
        "room": 0,
        "review": 0,
    }


async def test_a_root_that_is_not_there_is_already_destroyed(
    sample_world: AnySampleWorld,
) -> None:
    """Nothing happens."""
    async with sample_world.uow() as uow:
        await generic_destroyer(sample_ctx(), uow, Library, EntityId("9"))

    assert (await sample_world.left())["library"] == 0


async def test_a_root_missing_a_trunk_it_must_have_cannot_be_destroyed(
    sample_world: AnySampleWorld,
) -> None:
    """A library always has its shelf."""
    async with sample_world.uow() as uow:
        library = await uow.get_for(Library).create(
            Library.new_library(sample_ctx(), "Ana")
        )

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await generic_destroyer(sample_ctx(), uow, Library, library.ref_id)
