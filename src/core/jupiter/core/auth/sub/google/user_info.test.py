"""Tests for the Google user info."""

from cryptography.fernet import Fernet
from jupiter.core.auth.sub.google.google_auth_code import GoogleAuthCode
from jupiter.core.auth.sub.google.id_token_claims import GoogleIdTokenClaims
from jupiter.core.auth.sub.google.oauth_token_response import GoogleOAuthTokenResponse
from jupiter.core.auth.sub.google.refresh_token_encrypted import (
    GoogleRefreshTokenEncrypted,
)
from jupiter.core.auth.sub.google.refresh_token_plain import GoogleRefreshTokenPlain
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.auth.sub.google.user_info import GoogleUserInfo
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.users.name import UserName

_KEY = Fernet.generate_key().decode()
_CLAIMS = GoogleIdTokenClaims(
    sub=GoogleSubjectId("110169484474386276334"),
    email=EmailAddress("ada@example.com"),
    email_verified=True,
    name="Ada Lovelace",
    picture="https://lh3.googleusercontent.com/a/photo",
)

_ID_TOKEN = "header.payload.signature"  # nosec B105 - made up for the test


def _response(refresh_token: str | None) -> GoogleOAuthTokenResponse:
    return GoogleOAuthTokenResponse(
        access_token=GoogleAuthCode("ya29.access"),
        id_token=_ID_TOKEN,
        refresh_token=(
            GoogleRefreshTokenPlain(refresh_token) if refresh_token else None
        ),
    )


def test_from_oauth_keeps_the_profile_and_encrypts_the_refresh_token() -> None:
    """The profile comes from the claims, the refresh token is encrypted."""
    info = GoogleUserInfo.from_oauth(
        _response("1//refresh"), _CLAIMS, refresh_token_encryption_key=_KEY
    )

    assert info.google_subject_id == _CLAIMS.sub
    assert info.email_address == _CLAIMS.email
    assert info.user_name == UserName("Ada Lovelace")
    assert info.verified is True
    assert info.picture_url == _CLAIMS.picture
    assert info.encrypted_refresh_token is not None
    assert info.encrypted_refresh_token.to_plain(_KEY) == GoogleRefreshTokenPlain(
        "1//refresh"
    )


def test_from_oauth_without_a_refresh_token() -> None:
    """With no refresh token in the answer there is nothing to encrypt."""
    info = GoogleUserInfo.from_oauth(
        _response(None), _CLAIMS, refresh_token_encryption_key=_KEY
    )

    assert info.encrypted_refresh_token is None


def test_from_id_token_claims_takes_the_token_it_is_given() -> None:
    """The userinfo endpoint path passes on any rotated token as it is."""
    token = GoogleRefreshTokenEncrypted.from_plain(
        GoogleRefreshTokenPlain("1//rotated"), _KEY
    )

    assert GoogleUserInfo.from_id_token_claims(_CLAIMS).encrypted_refresh_token is None
    info = GoogleUserInfo.from_id_token_claims(_CLAIMS, encrypted_refresh_token=token)
    assert info.encrypted_refresh_token == token
    assert info.user_name == UserName("Ada Lovelace")
