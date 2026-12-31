"""Tests for loading a travel wish."""

import pytest
from jupiter.core.apps.vacations.sub.travel_wish.use_case.archive import (
    TravelWishArchiveArgs,
    TravelWishArchiveUseCase,
)
from jupiter.core.apps.vacations.sub.travel_wish.use_case.load import (
    TravelWishLoadArgs,
    TravelWishLoadUseCase,
)
from jupiter.core.apps.vacations.testing.builders import (
    a_travel_wish,
    travel_wish_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_travel_wish_is_loaded_with_its_place_and_access(
    world: World,
) -> None:
    """And its owner."""
    wish = await a_travel_wish(world, "Kyoto")

    result = await world.execute(
        TravelWishLoadUseCase,
        TravelWishLoadArgs(ref_id=wish.ref_id, allow_archived=None),
    )

    assert result.travel_wish == wish
    assert [str(location.name) for location in result.locations] == ["Kyoto"]
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_an_archived_travel_wish_is_loaded_only_when_asked_for(
    world: World,
) -> None:
    """Otherwise it is not found."""
    wish = await a_travel_wish(world)
    await world.execute(
        TravelWishArchiveUseCase, TravelWishArchiveArgs(ref_id=wish.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            TravelWishLoadUseCase,
            TravelWishLoadArgs(ref_id=wish.ref_id, allow_archived=False),
        )
    result = await world.execute(
        TravelWishLoadUseCase,
        TravelWishLoadArgs(ref_id=wish.ref_id, allow_archived=True),
    )
    assert result.travel_wish.archived


async def test_another_user_loads_my_travel_wish_once_shared(world: World) -> None:
    """With the access they were given."""
    bob = await another_user(world)
    wish = await a_travel_wish(world)
    args = TravelWishLoadArgs(ref_id=wish.ref_id, allow_archived=None)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(TravelWishLoadUseCase, args, as_user=bob)

    await invite(world, travel_wish_link(wish), bob)
    result = await world.execute(TravelWishLoadUseCase, args, as_user=bob)
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
