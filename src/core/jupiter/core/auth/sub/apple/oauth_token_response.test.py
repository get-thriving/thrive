"""Tests for the Apple OAuth token response."""

from jupiter.core.auth.sub.apple.apple_auth_code import AppleAuthCode
from jupiter.core.auth.sub.apple.oauth_token_response import AppleOAuthTokenResponse
from jupiter.core.auth.sub.apple.refresh_token_plain import AppleRefreshTokenPlain
from jupiter.core.testing.codecs import decoded_in
from jupiter.framework.realm.realm import WebRealm

_ACCESS_TOKEN = "ya29.access"  # nosec B105 - made up for the test
_ID_TOKEN = "header.payload.signature"  # nosec B105 - made up for the test
_REFRESH_TOKEN = "1//refresh"  # nosec B105 - made up for the test


def test_a_response_with_a_refresh_token_is_read() -> None:
    """The fields we need are read from the token endpoint's answer."""
    response = decoded_in(
        AppleOAuthTokenResponse,
        {
            "access_token": _ACCESS_TOKEN,
            "id_token": _ID_TOKEN,
            "refresh_token": _REFRESH_TOKEN,
        },
        WebRealm,
    )

    assert response == AppleOAuthTokenResponse(
        access_token=AppleAuthCode("ya29.access"),
        id_token=_ID_TOKEN,
        refresh_token=AppleRefreshTokenPlain("1//refresh"),
    )


def test_a_response_without_a_refresh_token_is_read() -> None:
    """A later sign in may come without a refresh token."""
    response = decoded_in(
        AppleOAuthTokenResponse,
        {"access_token": _ACCESS_TOKEN, "id_token": _ID_TOKEN},
        WebRealm,
    )

    assert response.refresh_token is None
