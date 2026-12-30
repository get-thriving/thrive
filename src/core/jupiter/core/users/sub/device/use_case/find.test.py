"""Tests for finding the devices of the user."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import (
    A_BROWSER,
    A_PHONE,
    a_browser_registering,
    an_iphone_app_registering,
    devices_of,
    register,
)


async def test_the_last_seen_is_first(world: World) -> None:
    """A browser used today comes before a phone last used yesterday."""
    await register(world, a_browser_registering())
    await register(world, an_iphone_app_registering())

    world.time.advance(days=1)
    await register(world, a_browser_registering())

    assert [d.device_id for d in await devices_of(world)] == [A_BROWSER, A_PHONE]


async def test_only_the_users_own_are_there(world: World) -> None:
    """The same browser is a device for each user who logs in from it."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    adas = await register(world)
    graces = await register(world, as_user=grace)

    assert adas.ref_id != graces.ref_id
    assert await devices_of(world) == [adas]
    assert await devices_of(world, as_user=grace) == [graces]
