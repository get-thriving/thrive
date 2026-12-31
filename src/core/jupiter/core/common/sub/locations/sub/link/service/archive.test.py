"""Tests for archiving the locations of an entity."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.locations.sub.link.root import LocationLinkRepository
from jupiter.core.common.sub.locations.sub.link.service.archive import (
    LocationLinkArchiveService,
)
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import (
    a_chore,
    create_location,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_link import EntityLink


async def _located_chore(world: World) -> EntityLink:
    chore = await a_chore(world)
    location = await create_location(world)
    await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(owner=chore, locations_ref_ids=[location.ref_id]),
    )
    return chore


async def test_archives_the_link_of_the_owner(world: World) -> None:
    """With the reason given."""
    chore = await _located_chore(world)

    async with world.uow() as uow:
        await LocationLinkArchiveService().archive_for_entity(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )
        link = await uow.get(LocationLinkRepository).load_optional_for_owner(chore)

    assert link is not None
    assert link.archived
    assert link.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER


async def test_leaves_an_archived_link_as_it_was(world: World) -> None:
    """The first reason stays."""
    chore = await _located_chore(world)
    async with world.uow() as uow:
        await LocationLinkArchiveService().archive_for_entity(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )

    async with world.uow() as uow:
        await LocationLinkArchiveService().archive_for_entity(
            world.domain_context(), uow, chore, JupiterArchivalReason.GC
        )
        link = await uow.get(LocationLinkRepository).load_optional_for_owner(chore)

    assert link is not None
    assert link.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.USER


async def test_does_nothing_for_an_owner_with_no_locations(world: World) -> None:
    """There is nothing to archive."""
    chore = await a_chore(world)

    async with world.uow() as uow:
        await LocationLinkArchiveService().archive_for_entity(
            world.domain_context(), uow, chore, JupiterArchivalReason.USER
        )
        link = await uow.get(LocationLinkRepository).load_optional_for_owner(chore)

    assert link is None
