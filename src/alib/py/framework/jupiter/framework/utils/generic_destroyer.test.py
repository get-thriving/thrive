"""Tests for the generic destroyer of everything under a root."""

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import (
    ContainsAtMostOne,
    ContainsOne,
    IsRefId,
    OwnsAtMostOne,
    OwnsMany,
    OwnsOne,
)
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_faults import found_twice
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


async def test_a_roots_stub_and_the_peers_its_crowns_name_go_too(
    sample_world: AnySampleWorld,
) -> None:
    """The library's card, and the room whatever it features."""
    shelf = await sample_world.new_shelf()
    await sample_world.new_library_card(shelf.parent_ref_id, 7)
    hall = await sample_world.new_room(shelf, "Hall")
    maps = await sample_world.new_display(hall, "Maps")
    async with sample_world.uow() as uow:
        await uow.get_for(Room).save(hall.feature(sample_ctx(), [maps.ref_id]))

    async with sample_world.uow() as uow:
        await generic_destroyer(sample_ctx(), uow, Library, shelf.parent_ref_id)

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(LibraryCard).load_by_parent(shelf.parent_ref_id)
    assert (await sample_world.left())["room"] == 0


async def test_a_root_may_be_without_what_it_has_at_most_one_of(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A library whose shelf, owned card and contained card are all optional."""
    monkeypatch.setattr(
        Library, "shelf", ContainsAtMostOne(Shelf, library_ref_id=IsRefId())
    )
    monkeypatch.setattr(
        Library,
        "owned_card",
        OwnsAtMostOne(LibraryCard, library_ref_id=IsRefId()),
        raising=False,
    )
    async with sample_world.uow() as uow:
        library = await uow.get_for(Library).create(
            Library.new_library(sample_ctx(), "Ana")
        )

    async with sample_world.uow() as uow:
        await generic_destroyer(sample_ctx(), uow, Library, library.ref_id)

    assert (await sample_world.left())["library"] == 0


async def test_what_a_root_owns_is_destroyed_with_it(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A stub it owns, rather than contains, goes as well."""
    monkeypatch.setattr(
        Library, "card", OwnsAtMostOne(LibraryCard, library_ref_id=IsRefId())
    )
    shelf = await sample_world.new_shelf()
    await sample_world.new_library_card(shelf.parent_ref_id, 7)

    async with sample_world.uow() as uow:
        await generic_destroyer(sample_ctx(), uow, Library, shelf.parent_ref_id)

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(LibraryCard).load_by_parent(shelf.parent_ref_id)


@pytest.mark.parametrize(
    "card",
    [
        ContainsOne(LibraryCard, library_ref_id=IsRefId()),
        OwnsOne(LibraryCard, library_ref_id=IsRefId()),
    ],
    ids=["contained", "owned"],
)
async def test_a_root_missing_a_stub_it_must_have_cannot_be_destroyed(
    sample_world: AnySampleWorld,
    monkeypatch: pytest.MonkeyPatch,
    card: ContainsOne[LibraryCard] | OwnsOne[LibraryCard],
) -> None:
    """A library that must have its card, and has none."""
    monkeypatch.setattr(Library, "card", card)
    shelf = await sample_world.new_shelf()

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await generic_destroyer(sample_ctx(), uow, Library, shelf.parent_ref_id)


async def test_a_root_owning_another_root_is_refused(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The entity is defined wrong."""
    monkeypatch.setattr(Library, "card", OwnsMany(Library, ref_id=IsRefId()))
    shelf = await sample_world.new_shelf()

    async with sample_world.uow() as uow:
        with pytest.raises(Exception, match="Unsupported RefsMany/OwnsLink"):
            await generic_destroyer(sample_ctx(), uow, Library, shelf.parent_ref_id)


async def test_records_gone_by_the_time_they_are_removed_are_skipped(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Another removal got to them first."""
    shelf = await sample_world.new_shelf()
    await sample_world.new_review(await sample_world.new_book(shelf), "ana")

    async with sample_world.uow() as uow:
        found_twice(monkeypatch, uow.get_for_record(Review), "find_all")
        await generic_destroyer(sample_ctx(), uow, Library, shelf.parent_ref_id)

    assert (await sample_world.left())["review"] == 0
