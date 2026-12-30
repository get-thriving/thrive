"""Tests for choosing which nudges a device gets."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.testing.builders import settings_of, turn_on
from jupiter.core.notifications.use_case.choose import (
    NotificationsChooseArgs,
    NotificationsChooseUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import register
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_device_gets_only_what_is_chosen(world: World) -> None:
    """Down to nothing at all."""
    device = await turn_on(world)
    for kinds in ([NotificationKind.HABITS_OF_THE_DAY], []):
        await world.execute(
            NotificationsChooseUseCase, NotificationsChooseArgs(device.ref_id, kinds)
        )
        settings = await settings_of(world, device)
        assert settings is not None
        assert settings.kinds == kinds


async def test_they_have_to_be_turned_on_from_the_device_first(world: World) -> None:
    """Only it knows its address."""
    device = await register(world)

    with pytest.raises(InputValidationError, match="from the device itself"):
        await world.execute(
            NotificationsChooseUseCase, NotificationsChooseArgs(device.ref_id, [])
        )


async def test_nobody_chooses_for_the_device_of_another(world: World) -> None:
    """It is not found."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    device = await turn_on(world)

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            NotificationsChooseUseCase,
            NotificationsChooseArgs(device.ref_id, []),
            as_user=grace,
        )
