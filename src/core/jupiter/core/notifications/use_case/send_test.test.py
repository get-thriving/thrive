"""Tests for sending a test notification."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.testing.builders import (
    an_address,
    settings_of,
    turn_on,
)
from jupiter.core.notifications.use_case.send_test import (
    NotificationsSendTestArgs,
    NotificationsSendTestUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import register
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_the_device_gets_one_and_the_user_hears_how_it_went(
    world: World,
) -> None:
    """A click on it opens the page of the device."""
    device = await turn_on(world)

    result = await world.execute(
        NotificationsSendTestUseCase, NotificationsSendTestArgs(device.ref_id)
    )

    assert result.answer == PushAnswer.SENT
    ((address, notification),) = world.notification_sender.sent
    assert address == an_address()
    assert str(notification.path) == f"/app/workspace/account/devices/{device.ref_id}"


async def test_a_device_that_is_gone_is_disconnected(world: World) -> None:
    """After which it has nowhere to send another to."""
    device = await turn_on(world)
    world.notification_sender.answers = [PushAnswer.DEVICE_GONE]
    args = NotificationsSendTestArgs(device.ref_id)

    result = await world.execute(NotificationsSendTestUseCase, args)

    assert result.answer == PushAnswer.DEVICE_GONE
    settings = await settings_of(world, device)
    assert settings is not None
    assert settings.push_address is None
    with pytest.raises(InputValidationError, match="are off"):
        await world.execute(NotificationsSendTestUseCase, args)


async def test_a_device_without_notifications_gets_none(world: World) -> None:
    """Nor does the one of another."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    device = await register(world)

    with pytest.raises(InputValidationError, match="are off"):
        await world.execute(
            NotificationsSendTestUseCase, NotificationsSendTestArgs(device.ref_id)
        )
    with pytest.raises(EntityNotFoundError):
        await world.execute(
            NotificationsSendTestUseCase,
            NotificationsSendTestArgs(device.ref_id),
            as_user=grace,
        )
