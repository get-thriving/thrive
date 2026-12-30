"""Tests for switching the notifications of a device on or off."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.testing.builders import (
    an_address,
    settings_of,
    switch,
    turn_on,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import register
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_device_goes_off_and_on_again(world: World) -> None:
    """At the address it had."""
    device = await turn_on(world)
    for is_on in (False, True):
        await switch(world, device, is_on=is_on)
        settings = await settings_of(world, device)
        assert settings is not None
        assert settings.is_on == is_on
        assert settings.push_address == an_address()


async def test_they_have_to_be_turned_on_from_the_device_first(world: World) -> None:
    """Only it knows its address."""
    device = await register(world)

    with pytest.raises(InputValidationError, match="from the device itself"):
        await switch(world, device, is_on=True)


async def test_nobody_switches_the_device_of_another(world: World) -> None:
    """It is not found."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    device = await turn_on(world)

    with pytest.raises(EntityNotFoundError):
        await switch(world, device, is_on=False, as_user=grace)
