"""Tests for loading a travel wish with what hangs off it."""

import pytest
from jupiter.core.apps.vacations.sub.travel_wish.service.load import (
    TravelWishLoadService,
)
from jupiter.core.apps.vacations.sub.travel_wish.use_case.archive import (
    TravelWishArchiveArgs,
    TravelWishArchiveUseCase,
)
from jupiter.core.apps.vacations.testing.builders import (
    a_travel_wish,
    travel_wish_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_travel_wish_is_loaded_with_its_place(world: World) -> None:
    """And no access status when no one asks."""
    wish = await a_travel_wish(world, "Kyoto")

    async with world.uow() as uow:
        result = await TravelWishLoadService().do_it(uow, wish)

    assert result.travel_wish == wish
    assert [str(location.name) for location in result.locations] == ["Kyoto"]
    assert (result.tags, result.contacts) == ([], [])
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_travel_wish_is_loaded_with_all_that_hangs_off_it(
    world: World,
) -> None:
    """Tags, contacts and places, and the asker's access."""
    wish = await a_travel_wish(world)
    await dress_up(world, travel_wish_link(wish), note=False)

    async with world.uow() as uow:
        result = await TravelWishLoadService().do_it(
            uow, wish, user_ref_id=world.user_ref_id
        )

    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert [str(location.name) for location in result.locations] == ["Big Ben"]
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_an_archived_travel_wish_is_loaded_only_when_asked_for(
    world: World,
) -> None:
    """It is read again, as it is now."""
    wish = await a_travel_wish(world)
    await world.execute(
        TravelWishArchiveUseCase, TravelWishArchiveArgs(ref_id=wish.ref_id)
    )

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await TravelWishLoadService().do_it(uow, wish)
        result = await TravelWishLoadService().do_it(uow, wish, allow_archived=True)
    assert result.travel_wish.archived
