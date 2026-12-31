"""What sends nudges to devices."""

from abc import ABC, abstractmethod

from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.push_channel import PushChannel


class NotificationSender(ABC):
    """Sends nudges to devices, through the channel of their address."""

    @property
    @abstractmethod
    def channels(self) -> list[PushChannel]:
        """The channels that are set up, and so can be offered."""

    @property
    @abstractmethod
    def web_push_public_key(self) -> str | None:
        """What a browser subscribes with, or None where web push is not set up."""

    @abstractmethod
    async def send(
        self, address: PushAddress, notification: Notification
    ) -> PushAnswer:
        """Send a nudge, and say what came of it."""
