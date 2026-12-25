"""Tests for the generic remover of everything that grows from a root."""

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import ContainsAtMostOne, ContainsOne, IsRefId
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.shelf import Shelf
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_faults import found_twice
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


async def test_a_roots_stub_stays(sample_world: AnySampleWorld) -> None:
    """Like its trunks."""
    shelf = await sample_world.new_shelf()
    card = await sample_world.new_library_card(shelf.parent_ref_id, 7)

    async with sample_world.uow() as uow:
        await generic_root_remover(
            sample_ctx(), uow, NoOpProgressReporter(), Library, shelf.parent_ref_id
        )

    async with sample_world.uow() as uow:
        assert (
            await uow.get_for(LibraryCard).load_by_parent(shelf.parent_ref_id) == card
        )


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
        await generic_root_remover(
            sample_ctx(), uow, NoOpProgressReporter(), Library, library.ref_id
        )

    assert (await sample_world.left())["library"] == 1


async def test_a_root_missing_a_trunk_it_must_have_is_refused(
    sample_world: AnySampleWorld,
) -> None:
    """A library always has its shelf."""
    async with sample_world.uow() as uow:
        library = await uow.get_for(Library).create(
            Library.new_library(sample_ctx(), "Ana")
        )

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await generic_root_remover(
                sample_ctx(), uow, NoOpProgressReporter(), Library, library.ref_id
            )


async def test_a_root_missing_a_stub_it_must_have_is_refused(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A library that must have its card, and has none."""
    monkeypatch.setattr(
        Library, "card", ContainsOne(LibraryCard, library_ref_id=IsRefId())
    )
    shelf = await sample_world.new_shelf()

    async with sample_world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await generic_root_remover(
                sample_ctx(),
                uow,
                NoOpProgressReporter(),
                Library,
                shelf.parent_ref_id,
            )


async def test_records_gone_by_the_time_they_are_removed_are_skipped(
    sample_world: AnySampleWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Another removal got to them first."""
    shelf = await sample_world.new_shelf()
    await sample_world.new_review(await sample_world.new_book(shelf), "ana")

    async with sample_world.uow() as uow:
        found_twice(monkeypatch, uow.get_for_record(Review), "find_all")
        await generic_root_remover(
            sample_ctx(), uow, NoOpProgressReporter(), Library, shelf.parent_ref_id
        )

    assert (await sample_world.left())["review"] == 0
