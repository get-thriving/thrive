"""Tests for turning notifications on for a device."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.testing.builders import (
    an_address,
    settings_of,
    switch,
    turn_on,
)
from jupiter.core.notifications.use_case.turn_on import (
    NotificationsTurnOnArgs,
    NotificationsTurnOnUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import A_BROWSER
from jupiter.framework.errors import InputValidationError


async def test_the_device_is_on(world: World) -> None:
    """At the address it came with."""
    device = await turn_on(world)

    settings = await settings_of(world, device)
    assert settings is not None
    assert settings.user_ref_id == world.user_ref_id
    assert settings.is_on
    assert settings.push_address == an_address()


async def test_a_device_that_was_switched_off_is_on_again(world: World) -> None:
    """At the new address."""
    device = await turn_on(world)
    await switch(world, device, is_on=False)

    await turn_on(world, "two")

    settings = await settings_of(world, device)
    assert settings is not None
    assert settings.is_on
    assert settings.push_address == an_address("two")


async def test_the_browser_goes_to_whoever_turns_them_on_last(world: World) -> None:
    """So nobody gets there what is meant for somebody else."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    before = await turn_on(world)

    after = await turn_on(world, as_user=grace)

    settings, graces = await settings_of(world, before), await settings_of(world, after)
    assert settings is not None
    assert settings.push_address is None
    assert graces is not None
    assert graces.push_address == an_address()


async def test_a_device_not_in_the_list_is_refused(world: World) -> None:
    """It has to be registered first, which opening Thrive does."""
    with pytest.raises(InputValidationError):
        await world.execute(
            NotificationsTurnOnUseCase,
            NotificationsTurnOnArgs(device_id=A_BROWSER, push_address=an_address()),
        )
