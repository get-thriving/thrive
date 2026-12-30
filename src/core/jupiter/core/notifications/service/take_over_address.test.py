"""Tests for taking a push address over."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.service.take_over_address import (
    TakeOverAddressService,
)
from jupiter.core.notifications.testing.builders import (
    an_address,
    settings_of,
    turn_on,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import ANOTHER_BROWSER


async def test_everyone_else_loses_the_address(world: World) -> None:
    """Whoever's they are, and not those with another one."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    ours = await turn_on(world, "one")
    other = await turn_on(world, "two", ANOTHER_BROWSER)
    graces = await turn_on(world, "three", as_user=grace)

    async with world.uow() as uow:
        await TakeOverAddressService().do_it(
            world.domain_context(), uow, graces.ref_id, an_address("one")
        )
        await TakeOverAddressService().do_it(
            world.domain_context(), uow, graces.ref_id, an_address("three")
        )

    addresses = {}
    for device in (ours, other, graces):
        settings = await settings_of(world, device)
        assert settings is not None
        addresses[device.ref_id] = settings.push_address
    assert addresses == {
        ours.ref_id: None,
        other.ref_id: an_address("two"),
        graces.ref_id: an_address("three"),
    }
