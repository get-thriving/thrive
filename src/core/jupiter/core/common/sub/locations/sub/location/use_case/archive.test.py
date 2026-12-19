"""Tests for archiving a location."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.locations.sub.link.root import LocationLinkRepository
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertArgs,
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.sub.location.use_case.archive import (
    LocationArchiveArgs,
    LocationArchiveUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import (
    TOWER_BRIDGE,
    a_vacation,
    create_location,
)
from jupiter.core.testing.world import World


async def test_takes_the_location_off_the_entities_it_is_on(world: World) -> None:
    """The other locations stay."""
    vacation = await a_vacation(world)
    big_ben = await create_location(world, "Big Ben")
    bridge = await create_location(world, "Tower Bridge", TOWER_BRIDGE)
    await world.execute(
        LocationLinkUpsertUseCase,
        LocationLinkUpsertArgs(
            owner=vacation, locations_ref_ids=[big_ben.ref_id, bridge.ref_id]
        ),
    )

    await world.execute(
        LocationArchiveUseCase, LocationArchiveArgs(ref_id=big_ben.ref_id)
    )

    async with world.uow() as uow:
        link = await uow.get(LocationLinkRepository).load_optional_for_owner(vacation)
        big_ben_after = await uow.get_for(Location).load_optional_by_id(
            big_ben.ref_id, allow_archived=True
        )
    assert link is not None
    assert link.locations_ref_ids == [bridge.ref_id]
    assert big_ben_after is not None
    assert big_ben_after.archived


async def test_another_user_cannot_archive_it(world: World) -> None:
    """A location belongs to its workspace."""
    location = await create_location(world, "Big Ben")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            LocationArchiveUseCase,
            LocationArchiveArgs(ref_id=location.ref_id),
            as_user=other_user,
        )
