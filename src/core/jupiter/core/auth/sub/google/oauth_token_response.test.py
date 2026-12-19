"""Tests for the Google OAuth token response."""

from jupiter.core.auth.sub.google.google_auth_code import GoogleAuthCode
from jupiter.core.auth.sub.google.oauth_token_response import GoogleOAuthTokenResponse
from jupiter.core.auth.sub.google.refresh_token_plain import GoogleRefreshTokenPlain
from jupiter.core.testing.codecs import decoded_in
from jupiter.framework.realm.realm import WebRealm

_ACCESS_TOKEN = "ya29.access"  # nosec B105 - made up for the test
_ID_TOKEN = "header.payload.signature"  # nosec B105 - made up for the test
_REFRESH_TOKEN = "1//refresh"  # nosec B105 - made up for the test


def test_a_response_with_a_refresh_token_is_read() -> None:
    """The fields we need are read from the token endpoint's answer."""
    response = decoded_in(
        GoogleOAuthTokenResponse,
        {
            "access_token": _ACCESS_TOKEN,
            "id_token": _ID_TOKEN,
            "refresh_token": _REFRESH_TOKEN,
        },
        WebRealm,
    )

    assert response == GoogleOAuthTokenResponse(
        access_token=GoogleAuthCode("ya29.access"),
        id_token=_ID_TOKEN,
        refresh_token=GoogleRefreshTokenPlain("1//refresh"),
    )


def test_a_response_without_a_refresh_token_is_read() -> None:
    """A later sign in may come without a refresh token."""
    response = decoded_in(
        GoogleOAuthTokenResponse,
        {"access_token": _ACCESS_TOKEN, "id_token": _ID_TOKEN},
        WebRealm,
    )

    assert response.refresh_token is None
