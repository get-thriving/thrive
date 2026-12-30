"""Tests for removing the devices a user stopped using."""

from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.service.remove_unseen import (
    UNSEEN_DAYS_TO_KEEP,
    RemoveUnseenDevicesService,
)
from jupiter.core.users.sub.device.testing.builders import (
    ANOTHER_BROWSER,
    a_browser_registering,
    devices_of,
    register,
)


async def _remove(world: World) -> int:
    user = await world.user()
    async with world.uow() as uow:
        return await RemoveUnseenDevicesService().do_it(
            world.domain_context(), uow, user
        )


async def test_a_device_is_kept_for_ninety_days_and_then_goes(world: World) -> None:
    """Counted from the day it was last seen."""
    await register(world)

    world.time.advance(days=UNSEEN_DAYS_TO_KEEP)
    assert await _remove(world) == 0

    world.time.advance(days=1)
    assert await _remove(world) == 1
    assert await devices_of(world) == []


async def test_a_device_still_in_use_stays(world: World) -> None:
    """However long ago it was first seen."""
    await register(world)
    await register(world, a_browser_registering(ANOTHER_BROWSER))
    world.time.advance(days=UNSEEN_DAYS_TO_KEEP)
    await register(world, a_browser_registering(ANOTHER_BROWSER))
    world.time.advance(days=1)

    assert await _remove(world) == 1
    assert [d.device_id for d in await devices_of(world)] == [ANOTHER_BROWSER]
