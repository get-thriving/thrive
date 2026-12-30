"""Tests for no longer sending anything to a device."""

from jupiter.core.notifications.testing.builders import settings_of, turn_on
from jupiter.core.notifications.use_case.disconnect import (
    NotificationsDisconnectArgs,
    NotificationsDisconnectUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import A_BROWSER, register


async def _disconnect(world: World) -> None:
    await world.execute(
        NotificationsDisconnectUseCase, NotificationsDisconnectArgs(A_BROWSER)
    )


async def test_the_address_goes_and_it_stays_on(world: World) -> None:
    """For when the user is back."""
    device = await turn_on(world)

    await _disconnect(world)

    settings = await settings_of(world, device)
    assert settings is not None
    assert settings.push_address is None
    assert settings.is_on


async def test_a_device_without_any_is_left_as_it_is(world: World) -> None:
    """Whoever logs out does it, and most have none."""
    await _disconnect(world)
    device = await register(world)
    await _disconnect(world)

    assert await settings_of(world, device) is None
