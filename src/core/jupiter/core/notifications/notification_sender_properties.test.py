"""Tests for what it takes to send nudges."""

import json
from typing import Final

import pytest
from jupiter.core.backend_blend import JupiterNotificationsBackend
from jupiter.core.env import Env
from jupiter.core.notifications.impl.web_push_key import WebPushKey
from jupiter.core.notifications.notification_sender_properties import (
    NotificationSenderProperties,
)
from jupiter.core.notifications.testing.keys import (
    AN_APPLE_KEY,
    a_firebase_account,
    pem_of,
)

_PUSH = JupiterNotificationsBackend.PUSH
_NOOP = JupiterNotificationsBackend.NOOP
_KEY: Final[str] = WebPushKey.generate().private_key_base64url


@pytest.fixture(autouse=True)
def _only_browsers(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "APPLE_PUSH_KEY_ID",
        "APPLE_PUSH_PRIVATE_KEY",
        "APPLE_TEAM_ID",
        "FIREBASE_SERVICE_ACCOUNT",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", f" {_KEY} ")
    monkeypatch.setenv("HOSTED_GLOBAL_LANDING_URL", "https://test.io")
    monkeypatch.setenv("BUNDLE_ID", "io.test.app")


def test_with_push_there_is_a_key() -> None:
    """And where to find us. The phones can come later. The key stays out of logs."""
    properties = NotificationSenderProperties.from_env(_PUSH, Env.PRODUCTION)

    assert properties.web_push_key is not None
    assert properties.web_push_key.private_key_base64url == _KEY
    assert properties.web_push_contact == "https://test.io"
    assert properties.apple_push_key is None
    assert properties.firebase_account is None
    assert 'web_push_key=WebPushKey("****************")' in repr(properties)


def test_the_phones_are_there_once_their_keys_are(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Apple has another service for what we build on our own machines."""
    monkeypatch.setenv("APPLE_TEAM_ID", "TEAM")
    monkeypatch.setenv("APPLE_PUSH_KEY_ID", "KEY")
    monkeypatch.setenv("APPLE_PUSH_PRIVATE_KEY", pem_of(AN_APPLE_KEY))
    monkeypatch.setenv("FIREBASE_SERVICE_ACCOUNT", json.dumps(a_firebase_account()))

    in_production = NotificationSenderProperties.from_env(_PUSH, Env.PRODUCTION)
    local = NotificationSenderProperties.from_env(_PUSH, Env.LOCAL)

    assert in_production.apple_push_key is not None
    assert in_production.firebase_account is not None
    assert in_production.apple_bundle_id == "io.test.app"
    assert (in_production.apple_is_sandbox, local.apple_is_sandbox) == (False, True)


@pytest.mark.parametrize(
    "missing", ["APPLE_TEAM_ID", "APPLE_PUSH_KEY_ID", "APPLE_PUSH_PRIVATE_KEY"]
)
def test_half_of_what_apple_takes_does_not_start(
    monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    """It is a mistake, and not a channel that is off."""
    monkeypatch.setenv("APPLE_TEAM_ID", "TEAM")
    monkeypatch.setenv("APPLE_PUSH_KEY_ID", "KEY")
    monkeypatch.setenv("APPLE_PUSH_PRIVATE_KEY", pem_of(AN_APPLE_KEY))
    monkeypatch.setenv(missing, "")

    with pytest.raises(Exception, match="go together"):
        NotificationSenderProperties.from_env(_PUSH, Env.PRODUCTION)


def test_without_push_there_is_no_key() -> None:
    """Even with one there."""
    properties = NotificationSenderProperties.from_env(_NOOP, Env.PRODUCTION)

    assert properties.web_push_key is None


def test_push_without_a_key_does_not_start(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rather than offer notifications that never come."""
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", " ")

    with pytest.raises(Exception, match="WEB_PUSH_PRIVATE_KEY is required"):
        NotificationSenderProperties.from_env(_PUSH, Env.PRODUCTION)


def test_push_with_a_broken_key_does_not_start(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nor does it say what the key was, as that ends up in a log."""
    monkeypatch.setenv("WEB_PUSH_PRIVATE_KEY", "a-broken-key")

    with pytest.raises(Exception, match="must be the 32 bytes") as caught:
        NotificationSenderProperties.from_env(_PUSH, Env.PRODUCTION)

    assert "a-broken-key" not in str(caught.value)
