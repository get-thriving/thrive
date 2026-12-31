"""Tests for loading the notifications of the user."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.device_notifications import DeviceNotifications
from jupiter.core.notifications.push_channel import PushChannel
from jupiter.core.notifications.testing.builders import turn_on
from jupiter.core.notifications.testing.recording_notification_sender import (
    A_WEB_PUSH_PUBLIC_KEY,
)
from jupiter.core.notifications.use_case.load import (
    NotificationsLoadArgs,
    NotificationsLoadUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import (
    ANOTHER_BROWSER,
    a_browser_registering,
    register,
)


async def test_the_settings_and_the_devices_of_the_user_come_back(world: World) -> None:
    """Of the devices they were ever turned on for, and nobody else's."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    await turn_on(world, "two", as_user=grace)
    device = await turn_on(world)
    await register(world, a_browser_registering(ANOTHER_BROWSER))

    result = await world.execute(NotificationsLoadUseCase, NotificationsLoadArgs())

    assert result.notification_settings.user.ref_id == world.user_ref_id
    assert result.devices == [
        DeviceNotifications(device.ref_id, is_on=True, is_connected=True)
    ]
    assert result.channels == list(PushChannel)
    assert result.web_push_public_key == A_WEB_PUSH_PUBLIC_KEY
