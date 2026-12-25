"""Tests for removing what is nested in an entity of its own type first."""

from jupiter.framework.entity import CrownEntity
from jupiter.framework.testing.sample.archival_reason import ArchivalReason
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample_context import sample_ctx
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.utils.nested_removal import remove_nested_first


async def test_the_deepest_are_handed_over_first(sample_world: AnySampleWorld) -> None:
    """Each nested entity after the ones nested in it, archived ones too."""
    shelf = await sample_world.new_shelf()
    hall = await sample_world.new_room(shelf, "Hall")
    east = await sample_world.new_room(shelf, "East", inside=hall)
    attic = await sample_world.new_room(shelf, "Attic", inside=east)
    west = await sample_world.new_room(shelf, "West", inside=hall)
    await sample_world.new_room(shelf, "Garden")
    async with sample_world.uow() as uow:
        await uow.get_for(Room).save(
            west.mark_archived(sample_ctx(), ArchivalReason.CLOSED)
        )

    handed: list[str] = []
    async with sample_world.uow() as uow:

        async def recurse(child: CrownEntity) -> None:
            await remove_nested_first(uow, child, recurse)
            handed.append(child.name.the_name)

        await remove_nested_first(uow, hall, recurse)

    assert handed[:2] == [attic.name.the_name, east.name.the_name]
    assert sorted(handed) == ["Attic", "East", "West"]


async def test_an_entity_that_does_not_nest_hands_nothing_over(
    sample_world: AnySampleWorld,
) -> None:
    """A book is in no other book."""
    book = await sample_world.new_book(await sample_world.new_shelf())

    handed: list[CrownEntity] = []
    async with sample_world.uow() as uow:

        async def recurse(child: CrownEntity) -> None:
            handed.append(child)

        await remove_nested_first(uow, book, recurse)

    assert handed == []
