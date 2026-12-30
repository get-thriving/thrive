"""Tests for the sender of where there are no notifications."""

from jupiter.core.notifications.impl.noop_notification_sender import (
    NoOpNotificationSender,
)
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.testing.builders import a_notification, an_address


async def test_it_offers_and_sends_nothing() -> None:
    """And is happy with it."""
    sender = NoOpNotificationSender()

    assert sender.channels == []
    assert sender.web_push_public_key is None
    assert await sender.send(an_address(), a_notification()) == PushAnswer.SENT
