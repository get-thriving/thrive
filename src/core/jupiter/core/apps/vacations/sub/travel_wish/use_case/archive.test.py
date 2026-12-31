"""Tests for archiving a travel wish."""

import pytest
from jupiter.core.apps.vacations.sub.travel_wish.root import TravelWish
from jupiter.core.apps.vacations.sub.travel_wish.use_case.archive import (
    TravelWishArchiveArgs,
    TravelWishArchiveUseCase,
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
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World


async def test_a_travel_wish_is_archived_with_its_links(world: World) -> None:
    """Its tags, contacts and places go with it."""
    wish = await a_travel_wish(world)
    await dress_up(world, travel_wish_link(wish), note=False)

    await world.execute(
        TravelWishArchiveUseCase, TravelWishArchiveArgs(ref_id=wish.ref_id)
    )

    async with world.uow() as uow:
        stored = await uow.get_for(TravelWish).load_by_id(
            wish.ref_id, allow_archived=True
        )
    hanging = await what_hangs_off(world, travel_wish_link(wish))
    assert stored.archived
    assert hanging["tag_links"] == [True]
    assert hanging["contact_links"] == [True]
    assert hanging["location_links"] == [True]


async def test_a_reader_cannot_archive_it(world: World) -> None:
    """Reading is not changing."""
    bob = await another_user(world)
    wish = await a_travel_wish(world)
    await invite(world, travel_wish_link(wish), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TravelWishArchiveUseCase,
            TravelWishArchiveArgs(ref_id=wish.ref_id),
            as_user=bob,
        )
