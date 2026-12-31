"""Tests for the Google ID token claims."""

from jupiter.core.auth.sub.google.id_token_claims import GoogleIdTokenClaims
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.codecs import decoded_in
from jupiter.core.users.name import UserName
from jupiter.framework.realm.realm import WebRealm


def _claims(name: str | None) -> GoogleIdTokenClaims:
    return GoogleIdTokenClaims(
        sub=GoogleSubjectId("110169484474386276334"),
        email=EmailAddress("ada.lovelace@example.com"),
        email_verified=True,
        name=name,
        picture=None,
    )


def test_claims_are_read_from_the_token_payload() -> None:
    """The fields we use come out of the ID token's payload."""
    claims = decoded_in(
        GoogleIdTokenClaims,
        {
            "sub": "110169484474386276334",
            "email": "ada.lovelace@example.com",
            "email_verified": True,
            "name": "Ada Lovelace",
            "picture": "https://lh3.googleusercontent.com/a/photo",
        },
        WebRealm,
    )

    assert claims.sub == GoogleSubjectId("110169484474386276334")
    assert claims.email == EmailAddress("ada.lovelace@example.com")
    assert claims.email_verified is True
    assert claims.picture == "https://lh3.googleusercontent.com/a/photo"


def test_the_user_name_is_the_name_from_the_token() -> None:
    """The name Google has, without the spaces around it."""
    assert _claims("  Ada Lovelace ").to_user_name() == UserName("Ada Lovelace")


def test_with_no_name_the_user_name_comes_from_the_email() -> None:
    """A missing or blank name falls back to the email's local part."""
    assert _claims(None).to_user_name() == UserName("ada.lovelace")
    assert _claims("   ").to_user_name() == UserName("ada.lovelace")
