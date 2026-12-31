"""A sender that reaches a device through the channel of its address."""

import logging
from typing import Final, assert_never

from jupiter.core.notifications.impl.apple_push import ApplePush
from jupiter.core.notifications.impl.firebase_push import FirebasePush
from jupiter.core.notifications.impl.web_push import WebPush
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_sender import NotificationSender
from jupiter.core.notifications.push_address import PushAddress
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.push_channel import PushChannel

LOGGER = logging.getLogger(__name__)


class PushNotificationSender(NotificationSender):
    """Sends a nudge through the channel of the address it is for."""

    _web_push: Final[WebPush]
    # None where the keys of the channel are not there.
    _apple_push: Final[ApplePush | None]
    _firebase_push: Final[FirebasePush | None]

    def __init__(
        self,
        web_push: WebPush,
        apple_push: ApplePush | None = None,
        firebase_push: FirebasePush | None = None,
    ) -> None:
        """Constructor."""
        self._web_push = web_push
        self._apple_push = apple_push
        self._firebase_push = firebase_push

    @property
    def channels(self) -> list[PushChannel]:
        """Those we have the keys of."""
        channels = [PushChannel.WEB_PUSH]
        if self._apple_push is not None:
            channels.append(PushChannel.APPLE)
        if self._firebase_push is not None:
            channels.append(PushChannel.FIREBASE)
        return channels

    @property
    def web_push_public_key(self) -> str | None:
        """What a browser subscribes with."""
        return self._web_push.public_key

    async def send(
        self, address: PushAddress, notification: Notification
    ) -> PushAnswer:
        """Send a nudge, and say what came of it."""
        channel: WebPush | ApplePush | FirebasePush | None
        if address.channel == PushChannel.WEB_PUSH:
            channel = self._web_push
        elif address.channel == PushChannel.APPLE:
            channel = self._apple_push
        elif address.channel == PushChannel.FIREBASE:
            channel = self._firebase_push
        else:
            assert_never(address.channel)

        if channel is None:
            # Its keys were there when the device was turned on, and are to come back.
            LOGGER.error("There are no keys to send to %s with", address.channel.value)
            return PushAnswer.TRY_AGAIN
        return await channel.send(address.target, notification)
