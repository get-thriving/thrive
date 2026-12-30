"""Tests for the sender that picks the channel."""

import httpx
from jupiter.core.notifications.impl.push_notification_sender import (
    PushNotificationSender,
)
from jupiter.core.notifications.impl.web_push import WebPush
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.testing.builders import a_notification, an_address
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider


async def test_a_browser_gets_a_web_push() -> None:
    """And subscribes with the key of that channel."""
    key = WebPushKey.generate()
    sender = PushNotificationSender(
        WebPush(
            key,
            "https://example.com",
            FixedTimeProvider(),
            httpx.MockTransport(lambda _: httpx.Response(410)),
        )
    )

    assert sender.web_push_public_key == key.public_key_base64url
    assert await sender.send(an_address(), a_notification()) == PushAnswer.DEVICE_GONE
