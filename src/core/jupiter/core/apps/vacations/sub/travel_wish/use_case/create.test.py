"""Tests for wishing to travel somewhere."""

import pytest
from jupiter.core.apps.vacations.sub.travel_wish.use_case.create import (
    TravelWishCreateArgs,
    TravelWishCreateUseCase,
)
from jupiter.core.apps.vacations.testing.builders import (
    a_travel_wish,
    travel_wish_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, status_of
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_travel_wish_is_named_after_its_place(world: World) -> None:
    """And linked to it, and owned by the one who wished it."""
    wish = await a_travel_wish(world, "Kyoto")

    async with world.uow() as uow:
        (link,) = await uow.get_for(LocationLink).find_all_generic(
            owner=travel_wish_link(wish)
        )
    status = await status_of(world, travel_wish_link(wish), world.user_ref_id)
    assert str(wish.name) == "Kyoto"
    assert len(link.locations_ref_ids) == 1
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_a_place_must_be_one_of_the_workspaces(world: World) -> None:
    """Another workspace's place is not found by its id."""
    bob = await another_user(world)
    adas_place = await create_location(world, "Kyoto")

    with pytest.raises(EntityNotFoundError, match="in this workspace"):
        await world.execute(
            TravelWishCreateUseCase,
            TravelWishCreateArgs(location_ref_id=adas_place.ref_id),
            as_user=bob,
        )


async def test_travel_wishes_need_the_feature(world: World) -> None:
    """Without it there are none to make."""
    await world.set_workspace_feature(WorkspaceFeature.VACATIONS, False)

    with pytest.raises(UnavailableForContextError):
        await a_travel_wish(world)
