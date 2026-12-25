"""Tests for renaming a travel wish."""

import pytest
from jupiter.core.apps.vacations.sub.travel_wish.name import TravelWishName
from jupiter.core.apps.vacations.sub.travel_wish.root import TravelWish
from jupiter.core.apps.vacations.sub.travel_wish.use_case.update import (
    TravelWishUpdateArgs,
    TravelWishUpdateUseCase,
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
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _rename(ref_id: EntityId, name: str) -> TravelWishUpdateArgs:
    return TravelWishUpdateArgs(
        ref_id=ref_id, name=UpdateAction.change_to(TravelWishName(name))
    )


async def test_a_travel_wish_is_renamed(world: World) -> None:
    """And stays so."""
    wish = await a_travel_wish(world, "Kyoto")

    result = await world.execute(
        TravelWishUpdateUseCase, _rename(wish.ref_id, "Kyoto in autumn")
    )

    async with world.uow() as uow:
        stored = await uow.get_for(TravelWish).load_by_id(wish.ref_id)
    assert str(result.updated_travel_wish.name) == "Kyoto in autumn"
    assert stored == result.updated_travel_wish


async def test_a_writer_renames_it_but_a_reader_cannot(world: World) -> None:
    """Changing needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    wish = await a_travel_wish(world)
    await invite(world, travel_wish_link(wish), bob, level=AccessLevel.READER)
    await invite(world, travel_wish_link(wish), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TravelWishUpdateUseCase, _rename(wish.ref_id, "Osaka"), as_user=bob
        )
    result = await world.execute(
        TravelWishUpdateUseCase, _rename(wish.ref_id, "Osaka"), as_user=grace
    )
    assert str(result.updated_travel_wish.name) == "Osaka"
