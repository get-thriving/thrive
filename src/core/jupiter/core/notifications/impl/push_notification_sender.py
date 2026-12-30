"""A sender that reaches a device through the channel of its address."""

from typing import Final, assert_never

from jupiter.core.notifications.impl.web_push import WebPush
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_sender import NotificationSender
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.push_channel import PushChannel


class PushNotificationSender(NotificationSender):
    """Sends a nudge through the channel of the address it is for."""

    _web_push: Final[WebPush]

    def __init__(self, web_push: WebPush) -> None:
        """Constructor."""
        self._web_push = web_push

    @property
    def web_push_public_key(self) -> str | None:
        """What a browser subscribes with."""
        return self._web_push.public_key

    async def send(
        self, address: PushAddress, notification: Notification
    ) -> PushAnswer:
        """Send a nudge, and say what came of it."""
        if address.channel == PushChannel.WEB_PUSH:
            return await self._web_push.send(address.target, notification)
        else:
            assert_never(address.channel)
