"""Tests for the plain Apple refresh token."""

import pytest
from jupiter.core.auth.sub.apple.refresh_token_plain import AppleRefreshTokenPlain
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.realm.realm import RealmDecodingError, WebRealm


def test_a_token_goes_through_the_web_unchanged() -> None:
    """The web gets the token as it is, and reads it back."""
    token = AppleRefreshTokenPlain("1//refresh")

    assert encoded_in(token, WebRealm) == "1//refresh"
    assert decoded_in(AppleRefreshTokenPlain, "1//refresh", WebRealm) == token


def test_a_token_must_be_a_string() -> None:
    """Anything but a string is refused."""
    with pytest.raises(RealmDecodingError):
        decoded_in(AppleRefreshTokenPlain, 12, WebRealm)
