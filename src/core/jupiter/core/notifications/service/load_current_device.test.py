"""Tests for loading the device a user is on."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.service.load_current_device import (
    LoadCurrentDeviceService,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import (
    A_BROWSER,
    ANOTHER_BROWSER,
    register,
)


async def test_a_device_is_found_among_those_of_the_user(world: World) -> None:
    """The same browser is another device for another user."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    device = await register(world)
    await register(world, as_user=grace)

    async with world.uow() as uow:
        service = LoadCurrentDeviceService()
        assert await service.do_it(uow, world.user_ref_id, A_BROWSER) == device
        assert await service.do_it(uow, world.user_ref_id, ANOTHER_BROWSER) is None
