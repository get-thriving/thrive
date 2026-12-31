"""Tests for the Apple ID token claims."""

from jupiter.core.auth.sub.apple.id_token_claims import AppleIdTokenClaims
from jupiter.core.testing.codecs import decoded_in
from jupiter.framework.realm.realm import WebRealm


def test_claims_accept_string_booleans() -> None:
    """Apple sometimes sends email_verified and is_private_email as strings."""
    claims = decoded_in(
        AppleIdTokenClaims,
        {
            "sub": "001234.abcdef",
            "email": "ada@privaterelay.appleid.com",
            "email_verified": "true",
            "is_private_email": "true",
        },
        WebRealm,
    )

    assert claims.email_verified is True
    assert claims.is_private_email is True
    assert claims.sub.the_value == "001234.abcdef"


def test_claims_allow_a_missing_private_email_flag() -> None:
    """is_private_email is optional on the ID token."""
    claims = decoded_in(
        AppleIdTokenClaims,
        {"sub": "001234.abcdef", "email": "ada@example.com", "email_verified": False},
        WebRealm,
    )

    assert claims.email_verified is False
    assert claims.is_private_email is None
