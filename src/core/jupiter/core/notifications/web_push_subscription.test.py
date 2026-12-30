"""Tests for what a browser gives us to push to it."""

import json

import pytest
from jupiter.core.notifications.testing.builders import a_subscription, base64url
from jupiter.core.notifications.web_push_subscription import WebPushSubscription
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize(
    "host",
    [
        "fcm.googleapis.com",
        "updates.push.services.mozilla.com",
        "web.push.apple.com",
        "wns2-by3p.notify.windows.com",
    ],
)
def test_the_push_services_of_the_browsers_are_known(host: str) -> None:
    """And written back the same way every time."""
    subscription = WebPushSubscription.from_json(a_subscription(host=host))

    assert subscription.endpoint == f"https://{host}/fcm/send/one"
    assert WebPushSubscription.from_json(subscription.to_json()) == subscription


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://fcm.googleapis.com/fcm/send/one",
        "https://fcm.googleapis.com.example.com/one",
        "https://notfcm.googleapis.com/one",
        "https://push.apple.com.example.com/one",
        "https://169.254.169.254/latest/meta-data",
        "https://localhost/one",
        "https://fcm.googleapis.com:8443/one",
        "https://fcm.googleapis.com:port/one",
        "https://someone@fcm.googleapis.com/one",
        "https://:secret@fcm.googleapis.com/one",
        "https://fcm.googleapis.com/" + "a" * 2048,
        "",
        7,
    ],
)
def test_any_other_address_is_refused(endpoint: object) -> None:
    """Our servers call it, so it can't be just anything."""
    with pytest.raises(InputValidationError, match="push service"):
        WebPushSubscription.from_json(a_subscription(endpoint=endpoint))


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        "[]",
        "{}",
        a_subscription(keys=None),
        a_subscription(keys={"p256dh": 7, "auth": "AAAA"}),
        a_subscription(keys={"p256dh": "not base64!", "auth": "AAAA"}),
    ],
)
def test_what_is_no_subscription_is_refused(raw: str) -> None:
    """Whatever it is."""
    with pytest.raises(InputValidationError, match="not a web push subscription"):
        WebPushSubscription.from_json(raw)


def test_keys_of_the_wrong_kind_are_refused() -> None:
    """They could not be encrypted with."""
    auth = base64url(b"a" * 16)
    for key in (b"\x04" * 64, b"\x02" * 65):
        with pytest.raises(InputValidationError, match="key"):
            WebPushSubscription.from_json(
                a_subscription(keys={"p256dh": base64url(key), "auth": auth})
            )
    good = json.loads(a_subscription())["keys"]["p256dh"]
    with pytest.raises(InputValidationError, match="secret"):
        WebPushSubscription.from_json(
            a_subscription(keys={"p256dh": good, "auth": base64url(b"short")})
        )


def test_it_is_not_shown() -> None:
    """In a log or an error, say."""
    subscription = WebPushSubscription.from_json(a_subscription())

    assert repr(subscription) == 'WebPushSubscription("****************")'
    assert str(subscription) == "****************"
