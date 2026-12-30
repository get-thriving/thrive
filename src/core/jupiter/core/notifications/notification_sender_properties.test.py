"""Tests for what it takes to send nudges."""

import pytest
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.notifications.impl.noop_notification_sender import (
    NoOpNotificationSender,
)
from jupiter.core.notifications.impl.push_notification_sender import (
    PushNotificationSender,
)
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.notification_sender_properties import (
    NotificationSenderProperties,
)
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider

_PUSH = JupiterNotificationsBackend.PUSH
_NOOP = JupiterNotificationsBackend.NOOP


def test_with_push_it_sends_with_the_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """The one browsers are given the public half of."""
    key = WebPushKey.generate()
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", key.private_key_base64url)

    sender = NotificationSenderProperties.from_env(_PUSH).build(FixedTimeProvider())

    assert isinstance(sender, PushNotificationSender)
    assert sender.web_push_public_key == key.public_key_base64url


def test_without_push_it_sends_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Even with a key there."""
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", "whatever")

    sender = NotificationSenderProperties.from_env(_NOOP).build(FixedTimeProvider())

    assert isinstance(sender, NoOpNotificationSender)


def test_push_without_a_key_does_not_start(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rather than offer notifications that never come."""
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", " ")

    with pytest.raises(Exception, match="WEB_PUSH_PRIVATE_KEY is required"):
        NotificationSenderProperties.from_env(_PUSH)
