"""Tests for the Apple user info."""

import pytest
from cryptography.fernet import Fernet
from jupiter.core.auth.sub.apple.apple_auth_code import AppleAuthCode
from jupiter.core.auth.sub.apple.id_token_claims import AppleIdTokenClaims
from jupiter.core.auth.sub.apple.oauth_token_response import AppleOAuthTokenResponse
from jupiter.core.auth.sub.apple.refresh_token_plain import AppleRefreshTokenPlain
from jupiter.core.auth.sub.apple.subject_id import AppleSubjectId
from jupiter.core.auth.sub.apple.user_info import AppleUserInfo
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.users.name import UserName

_ID_TOKEN = "header.payload.signature"  # nosec B105 - made up for the test

_KEY = Fernet.generate_key().decode()
_EMAIL = EmailAddress("ada.lovelace@example.com")
_CLAIMS = AppleIdTokenClaims(
    sub=AppleSubjectId("001234.abcdef"),
    email=_EMAIL,
    email_verified=True,
    is_private_email=None,
)


def _response(refresh_token: str | None) -> AppleOAuthTokenResponse:
    return AppleOAuthTokenResponse(
        access_token=AppleAuthCode("access"),
        id_token=_ID_TOKEN,
        refresh_token=AppleRefreshTokenPlain(refresh_token) if refresh_token else None,
    )


def test_from_oauth_uses_the_first_sign_in_name_and_encrypts_the_token() -> None:
    """The name comes from Apple's user payload, the refresh token is encrypted."""
    info = AppleUserInfo.from_oauth(
        _response("refresh"),
        _CLAIMS,
        user_json='{"name":{"firstName":"Ada","lastName":"Lovelace"}}',
        refresh_token_encryption_key=_KEY,
    )

    assert info.apple_subject_id == _CLAIMS.sub
    assert info.email_address == _EMAIL
    assert info.user_name == UserName("Ada Lovelace")
    assert info.verified is True
    assert info.encrypted_refresh_token is not None
    assert info.encrypted_refresh_token.to_plain(_KEY) == AppleRefreshTokenPlain(
        "refresh"
    )


def test_from_oauth_without_a_refresh_token() -> None:
    """With no refresh token in the answer there is nothing to encrypt."""
    info = AppleUserInfo.from_oauth(
        _response(None), _CLAIMS, user_json=None, refresh_token_encryption_key=_KEY
    )

    assert info.encrypted_refresh_token is None
    assert info.user_name == UserName("ada.lovelace")


def test_one_name_part_is_enough() -> None:
    """A first name alone, or a last name alone, is the user's name."""
    assert AppleUserInfo.user_name_from_apple_user_json(
        '{"name":{"firstName":" Ada ","lastName":""}}', _EMAIL
    ) == UserName("Ada")
    assert AppleUserInfo.user_name_from_apple_user_json(
        '{"name":{"lastName":"Lovelace"}}', _EMAIL
    ) == UserName("Lovelace")


@pytest.mark.parametrize(
    "user_json",
    [
        None,
        "",
        "{not json",
        "[1, 2]",
        '{"email":"ada@example.com"}',
        '{"name":"Ada"}',
        '{"name":{"firstName":"  ","lastName":3}}',
    ],
)
def test_without_a_usable_name_the_email_local_part_is_used(
    user_json: str | None,
) -> None:
    """Apple sends the name only once; otherwise the email names the user."""
    assert AppleUserInfo.user_name_from_apple_user_json(user_json, _EMAIL) == UserName(
        "ada.lovelace"
    )
