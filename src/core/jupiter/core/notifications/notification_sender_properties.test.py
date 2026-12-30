"""Tests for what it takes to send nudges."""

import pytest
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.notifications.notification_sender_properties import (
    NotificationSenderProperties,
)

_PUSH = JupiterNotificationsBackend.PUSH
_NOOP = JupiterNotificationsBackend.NOOP


def test_with_push_there_is_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """And where to find us. The key stays out of what is logged."""
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", " a-secret ")
    monkeypatch.setenv("HOSTED_GLOBAL_LANDING_URL", "https://test.io")

    properties = NotificationSenderProperties.from_env(_PUSH)

    assert properties.web_push_private_key == "a-secret"
    assert properties.web_push_contact == "https://test.io"
    assert "a-secret" not in repr(properties)


def test_without_push_there_is_no_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Even with one there."""
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", "whatever")

    properties = NotificationSenderProperties.from_env(_NOOP)

    assert properties.web_push_private_key == ""


def test_push_without_a_key_does_not_start(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rather than offer notifications that never come."""
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", " ")

    with pytest.raises(Exception, match="WEB_PUSH_PRIVATE_KEY is required"):
        NotificationSenderProperties.from_env(_PUSH)
