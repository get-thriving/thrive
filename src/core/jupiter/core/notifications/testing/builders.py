"""Builders for nudges and the devices that get them."""

import base64
import json

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from jupiter.core.common.url_path import UrlPath
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_log_entry import (
    NotificationLogEntry,
    NotificationLogEntryRepository,
)
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.use_case.do_all import (
    NotificationsDoAllArgs,
    NotificationsDoAllUseCase,
)
from jupiter.core.notifications.use_case.switch_device import (
    NotificationsSwitchDeviceArgs,
    NotificationsSwitchDeviceUseCase,
)
from jupiter.core.notifications.use_case.turn_on import (
    NotificationsTurnOnArgs,
    NotificationsTurnOnUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.device_id import DeviceId
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.device.testing.builders import (
    A_BROWSER,
    a_browser_registering,
    register,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp

A_BROWSERS_KEY = ec.derive_private_key(20260615, ec.SECP256R1())
A_BROWSERS_SECRET = b"sixteen-bytes-ok"


def a_subscription(
    name: str = "one", *, host: str = "fcm.googleapis.com", **overrides: object
) -> str:
    """What a browser gives when it subscribes, as JSON."""
    return json.dumps(
        {
            "endpoint": f"https://{host}/fcm/send/{name}",
            "expirationTime": None,
            "keys": {
                "p256dh": base64url(
                    A_BROWSERS_KEY.public_key().public_bytes(
                        serialization.Encoding.X962,
                        serialization.PublicFormat.UncompressedPoint,
                    )
                ),
                "auth": base64url(A_BROWSERS_SECRET),
            },
            **overrides,
        }
    )


def an_address(name: str = "one") -> PushAddress:
    """The push address of a browser."""
    return PushAddress.from_client(f"web-push {a_subscription(name)}")


def base64url(raw: bytes) -> str:
    """Bytes as browsers write them."""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def a_notification(**overrides: str) -> Notification:
    """A nudge that is good for an hour after the tests' time."""
    return Notification(
        title=overrides.get("title", "1 habit left today"),
        text=overrides.get("text", "Read a book"),
        path=UrlPath("/app/workspace/core/inbox-tasks"),
        expires_at=Timestamp.from_components(2026, 6, 15, 10, 0),
    )


async def turn_on(
    world: World,
    address: str = "one",
    device_id: DeviceId = A_BROWSER,
    *,
    as_user: EntityId | None = None,
) -> Device:
    """Have a user turn notifications on in a browser of theirs."""
    device = await register(world, a_browser_registering(device_id), as_user=as_user)
    await world.execute(
        NotificationsTurnOnUseCase,
        NotificationsTurnOnArgs(device_id=device_id, push_address=an_address(address)),
        as_user=as_user,
    )
    return device


async def switch(
    world: World, device: Device, *, is_on: bool, as_user: EntityId | None = None
) -> None:
    """Have a user switch the notifications of a device of theirs on or off."""
    await world.execute(
        NotificationsSwitchDeviceUseCase,
        NotificationsSwitchDeviceArgs(device.ref_id, is_on),
        as_user=as_user,
    )


async def settings_of(
    world: World, device: Device
) -> DeviceNotificationSettings | None:
    """Whether a device gets nudges, and where."""
    async with world.uow() as uow:
        return await uow.get(DeviceNotificationSettingsRepository).load_by_key_optional(
            device.ref_id
        )


async def log_of(
    world: World, user_ref_id: EntityId | None = None
) -> list[NotificationLogEntry]:
    """What was decided about the nudges of a user, the world's by default."""
    async with world.uow() as uow:
        return await uow.get(NotificationLogEntryRepository).find_all(
            user_ref_id or world.user_ref_id
        )


async def run_the_cron(world: World) -> None:
    """Nudge every user whose time has come."""
    await world.execute(NotificationsDoAllUseCase, NotificationsDoAllArgs())
