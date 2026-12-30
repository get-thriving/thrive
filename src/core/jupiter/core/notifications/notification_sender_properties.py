"""What it takes to send nudges, from the environment."""

import os
from dataclasses import dataclass, field

from jupiter.core.backend_blend import JupiterNotificationsBackend


@dataclass(frozen=True)
class NotificationSenderProperties:
    """What it takes to send nudges: nothing at all where they are off."""

    # Empty where they are off. A secret, so kept out of reprs and logs.
    web_push_private_key: str = field(repr=False)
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
            return NotificationSenderProperties("", contact)
        if raw_key == "":
            raise Exception("WEB_PUSH_PRIVATE_KEY is required when NOTIFICATIONS=push")
        return NotificationSenderProperties(raw_key, contact)
