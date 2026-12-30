"""Tests for noting where a device gets its pushes now."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.testing.builders import (
    an_address,
    settings_of,
    turn_on,
)
from jupiter.core.notifications.use_case.disconnect import (
    NotificationsDisconnectArgs,
    NotificationsDisconnectUseCase,
)
from jupiter.core.notifications.use_case.reconnect import (
    NotificationsReconnectArgs,
    NotificationsReconnectUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import A_BROWSER, register
from jupiter.framework.base.entity_id import EntityId


async def _reconnect(
    world: World, address: str = "one", as_user: EntityId | None = None
) -> None:
    await world.execute(
        NotificationsReconnectUseCase,
        NotificationsReconnectArgs(
            device_id=A_BROWSER, push_address=an_address(address)
        ),
        as_user=as_user,
    )


async def test_who_logs_in_again_gets_their_nudges_back(world: World) -> None:
    """Even when somebody else had the browser in the meantime."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    device = await turn_on(world)
    await world.execute(
        NotificationsDisconnectUseCase, NotificationsDisconnectArgs(A_BROWSER)
    )
    graces = await turn_on(world, as_user=grace)

    await _reconnect(world)

    settings, hers = await settings_of(world, device), await settings_of(world, graces)
    assert settings is not None
    assert settings.push_address == an_address()
    assert hers is not None
    assert hers.push_address is None


async def test_it_turns_nothing_on(world: World) -> None:
    """For a device that isn't there, or that never had them."""
    await _reconnect(world)
    device = await register(world)
    await _reconnect(world)

    assert await settings_of(world, device) is None


async def test_who_never_turned_them_on_takes_no_address(world: World) -> None:
    """They'd leave the one who did with nothing."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    device = await turn_on(world)
    await register(world, as_user=grace)

    await _reconnect(world, as_user=grace)

    settings = await settings_of(world, device)
    assert settings is not None
    assert settings.push_address == an_address()
