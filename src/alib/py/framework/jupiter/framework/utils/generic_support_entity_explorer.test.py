"""Tests for the explorer of the support entities linked to an entity."""

import pytest
from jupiter.framework.entity import IsRefId, OwnsMany
from jupiter.framework.testing.sample.book import Book
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.utils.generic_support_entity_explorer import (
    generic_support_entity_explorer,
)


async def test_the_support_entities_an_entity_owns_are_found(
    sample_world: AnySampleWorld,
) -> None:
    """By their type and id, archived or not."""
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf, "Dune")
    other = await sample_world.new_book(shelf, "Emma")
    bookmark = await sample_world.new_bookmark(book)
    await sample_world.new_bookmark(other)

    async with sample_world.uow() as uow:
        found = await generic_support_entity_explorer(uow, book)

    assert found == [("Bookmark", bookmark.ref_id)]


async def test_an_entity_that_owns_nothing_has_no_support(
    sample_world: AnySampleWorld,
) -> None:
    """A room owns nothing."""
    hall = await sample_world.new_room(await sample_world.new_shelf(), "Hall")

    async with sample_world.uow() as uow:
        assert await generic_support_entity_explorer(uow, hall) == []


async def test_only_crown_entities_are_explored_through_their_own_links(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A link to what is no crown is passed over, and a room's displays own no support."""
    monkeypatch.setattr(
        Book, "bookmark", OwnsMany(LibraryCard, library_ref_id=IsRefId())
    )
    shelf = await sample_world.new_shelf()
    book = await sample_world.new_book(shelf)
    hall = await sample_world.new_room(shelf, "Hall")
    await sample_world.new_display(hall, "Window")

    async with sample_world.uow() as uow:
        from_the_book = await generic_support_entity_explorer(uow, book)
        from_the_hall = await generic_support_entity_explorer(uow, hall)

    assert from_the_book == []
    assert from_the_hall == []
