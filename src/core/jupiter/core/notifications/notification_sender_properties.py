"""What it takes to send nudges, from the environment."""

import os
from dataclasses import dataclass

from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.notifications.impl.noop_notification_sender import (
    NoOpNotificationSender,
)
from jupiter.core.notifications.impl.push_notification_sender import (
    PushNotificationSender,
)
from jupiter.core.notifications.impl.web_push import WebPush
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.notification_sender import NotificationSender
from jupiter.framework.time_provider import TimeProvider


@dataclass(frozen=True)
class NotificationSenderProperties:
    """What it takes to send nudges: nothing at all where they are off."""

    web_push_key: WebPushKey | None
    # Where a push service can find us, when something is wrong with what we send.
    web_push_contact: str

    @staticmethod
    def from_env(
        notifications_backend: JupiterNotificationsBackend,
    ) -> "NotificationSenderProperties":
        """Read them, and refuse to start without the key where notifications are on."""
        raw_key = os.getenv("WEB_PUSH_PRIVATE_KEY", "").strip()
        contact = os.getenv("HOSTED_GLOBAL_LANDING_URL", "").strip()
        if notifications_backend == JupiterNotificationsBackend.NOOP:
            return NotificationSenderProperties(None, contact)
        if raw_key == "":
            raise Exception("WEB_PUSH_PRIVATE_KEY is required when NOTIFICATIONS=push")
        return NotificationSenderProperties(WebPushKey.from_base64url(raw_key), contact)

    def build(self, time_provider: TimeProvider) -> NotificationSender:
        """The sender these are for."""
        if self.web_push_key is None:
            return NoOpNotificationSender()
        return PushNotificationSender(
            WebPush(self.web_push_key, self.web_push_contact, time_provider)
        )
