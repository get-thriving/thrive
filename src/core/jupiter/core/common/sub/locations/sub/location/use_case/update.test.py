"""Tests for changing a location."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.locations.sub.location.name import LocationName
from jupiter.core.common.sub.locations.sub.location.use_case.update import (
    LocationUpdateArgs,
    LocationUpdateUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import (
    TOWER_BRIDGE,
    create_location,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _rename(ref_id: EntityId, name: str) -> LocationUpdateArgs:
    return LocationUpdateArgs(
        ref_id=ref_id,
        name=UpdateAction.change_to(LocationName(name)),
        is_key=UpdateAction.change_to(True),
        address_line=UpdateAction.do_nothing(),
        country=UpdateAction.do_nothing(),
        gps=UpdateAction.change_to(TOWER_BRIDGE),
    )


async def test_changes_the_location(world: World) -> None:
    """What is asked, and keeps the rest."""
    location = await create_location(world, "Big Ben")

    result = await world.execute(
        LocationUpdateUseCase, _rename(location.ref_id, "Tower Bridge")
    )

    assert result.updated_location.name == LocationName("Tower Bridge")
    assert result.updated_location.is_key
    assert result.updated_location.gps == TOWER_BRIDGE


async def test_another_user_cannot_change_it(world: World) -> None:
    """A location belongs to its workspace."""
    location = await create_location(world, "Big Ben")
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            LocationUpdateUseCase, _rename(location.ref_id, "Mine"), as_user=other_user
        )
