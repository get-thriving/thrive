"""Tests for finding the locations of a workspace."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.sub.location.use_case.find import (
    LocationFindArgs,
    LocationFindUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import (
    TOWER_BRIDGE,
    create_location,
)
from jupiter.core.testing.world import World


async def _names(world: World, args: LocationFindArgs) -> list[str]:
    result = await world.execute(LocationFindUseCase, args)
    return sorted(str(location.name) for location in result.locations)


async def test_finds_the_locations_not_archived(world: World) -> None:
    """Unless asked for the archived ones too."""
    await create_location(world, "Big Ben")
    bridge = await create_location(world, "Tower Bridge", TOWER_BRIDGE)
    async with world.uow() as uow:
        await uow.get_for(Location).save(
            bridge.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    assert await _names(world, LocationFindArgs(None, None)) == ["Big Ben"]
    assert await _names(world, LocationFindArgs(True, None)) == [
        "Big Ben",
        "Tower Bridge",
    ]


async def test_finds_only_the_locations_asked_for(world: World) -> None:
    """By their ids, in the user's workspace only."""
    big_ben = await create_location(world, "Big Ben")
    await create_location(world, "Tower Bridge", TOWER_BRIDGE)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    bobs = await create_location(world, "Bob's", as_user=other_user)

    assert await _names(world, LocationFindArgs(None, [big_ben.ref_id])) == ["Big Ben"]
    assert await _names(world, LocationFindArgs(None, [bobs.ref_id])) == []
