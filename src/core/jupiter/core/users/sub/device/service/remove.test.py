"""Tests for removing a device."""

from jupiter.core.notifications.testing.builders import settings_of, turn_on
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.core.users.sub.device.service.remove import RemoveDeviceService
from jupiter.core.users.sub.device.testing.builders import (
    ANOTHER_BROWSER,
    a_browser_registering,
    devices_of,
    register,
)


async def test_a_device_goes_with_its_notifications(world: World) -> None:
    """If it had any, and the others stay."""
    with_some = await turn_on(world)
    without = await register(world, a_browser_registering(ANOTHER_BROWSER))
    stays = await turn_on(world, "three", DeviceId("3" * 64))

    async with world.uow() as uow:
        for device in (with_some, without):
            await RemoveDeviceService().do_it(world.domain_context(), uow, device)

    assert await devices_of(world) == [stays]
    assert await settings_of(world, with_some) is None
    assert await settings_of(world, stays) is not None
