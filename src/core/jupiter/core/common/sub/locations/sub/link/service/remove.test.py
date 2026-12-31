"""Tests for removing the locations of an entity."""

from jupiter.core.common.sub.locations.sub.link.root import LocationLinkRepository
from jupiter.core.common.sub.locations.sub.link.service.remove import (
    LocationLinkRemoveService,
)
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.testing.builders import (
    a_chore,
    create_location,
)
from jupiter.core.testing.world import World


async def test_removes_the_link_and_keeps_the_locations(world: World) -> None:
    """The locations are the workspace's, the link was the entity's."""
    chore = await a_chore(world)
    location = await create_location(world)
    await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(owner=chore, locations_ref_ids=[location.ref_id]),
    )

    async with world.uow() as uow:
        await LocationLinkRemoveService().remove_for_entity(
            world.domain_context(), uow, chore
        )
        link = await uow.get(LocationLinkRepository).load_optional_for_owner(chore)
        kept = await uow.get_for(Location).load_optional_by_id(location.ref_id)

    assert link is None
    assert kept is not None


async def test_does_nothing_for_an_owner_with_no_locations(world: World) -> None:
    """There is nothing to remove."""
    chore = await a_chore(world)

    async with world.uow() as uow:
        await LocationLinkRemoveService().remove_for_entity(
            world.domain_context(), uow, chore
        )
        link = await uow.get(LocationLinkRepository).load_optional_for_owner(chore)

    assert link is None
