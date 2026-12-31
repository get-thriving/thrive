"""Tests for the key that Thrive signs its web pushes with."""

import base64

import pytest
from jupiter.core.notifications.impl.web_push_key import WebPushKey


def test_a_key_is_read_back_from_its_private_half() -> None:
    """With the public half a browser wants: a point, not compressed."""
    key = WebPushKey.generate()

    again = WebPushKey.from_base64url(key.private_key_base64url)

    assert again.public_key_base64url == key.public_key_base64url
    public = base64.urlsafe_b64decode(key.public_key_base64url + "=")
    assert (len(public), public[0]) == (65, 4)
    assert again.private_key_pem.startswith("-----BEGIN PRIVATE KEY-----")


@pytest.mark.parametrize("raw", ["", "AAAA", "not base64!", "A" * 43])
def test_what_is_no_key_is_refused_without_showing_it(raw: str) -> None:
    """As the error ends up in a log."""
    with pytest.raises(Exception, match="must be the 32 bytes") as caught:
        WebPushKey.from_base64url(raw)

    assert raw == "" or raw not in str(caught.value)


def test_it_is_not_shown() -> None:
    """In a log, say."""
    key = WebPushKey.generate()

    assert repr(key) == 'WebPushKey("****************")'
    assert str(key) == "****************"
