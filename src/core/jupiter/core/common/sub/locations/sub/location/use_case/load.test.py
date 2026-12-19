"""Tests for loading a location."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.locations.sub.location.name import LocationName
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.sub.location.use_case.load import (
    LocationLoadArgs,
    LocationLoadUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_loads_a_location(world: World) -> None:
    """By its id."""
    location = await create_location(world, "Big Ben")

    result = await world.execute(
        LocationLoadUseCase, LocationLoadArgs(location.ref_id, None)
    )

    assert result.location.name == LocationName("Big Ben")


async def test_loads_an_archived_location_only_when_asked(world: World) -> None:
    """Archived locations are hidden by default."""
    location = await create_location(world, "Big Ben")
    async with world.uow() as uow:
        await uow.get_for(Location).save(
            location.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            LocationLoadUseCase, LocationLoadArgs(location.ref_id, None)
        )
    result = await world.execute(
        LocationLoadUseCase, LocationLoadArgs(location.ref_id, True)
    )
    assert result.location.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """A location belongs to its workspace."""
    location = await create_location(world, "Big Ben")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            LocationLoadUseCase,
            LocationLoadArgs(location.ref_id, None),
            as_user=other_user,
        )
