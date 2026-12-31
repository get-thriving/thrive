"""Tests for the Google account a user signs in with."""

from jupiter.core.auth.sub.google.root import AuthGoogle
from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.auth.testing.builders import (
    google_refresh_token,
    google_refresh_token_plain,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_CTX = make_domain_context(DEFAULT_TEST_TIME)


def _auth() -> AuthGoogle:
    return AuthGoogle.new_auth_google(
        _CTX,
        user_ref_id=EntityId("1"),
        google_subject_id=GoogleSubjectId("subject-1"),
        refresh_token=google_refresh_token("first"),
    ).assign_ref_id(EntityId("4"))


def test_a_new_record_belongs_to_the_user_with_a_live_token() -> None:
    """The token Google gave on signing in."""
    auth = _auth()

    assert auth.user.ref_id == EntityId("1")
    assert auth.google_subject_id == GoogleSubjectId("subject-1")
    assert google_refresh_token_plain(auth.refresh_token) == "first"
    assert not auth.refresh_token_expired


def test_an_expired_token_is_marked_and_kept() -> None:
    """So that the user can be asked to sign in again."""
    auth = _auth().expire_refresh_token(_CTX)

    assert auth.refresh_token_expired
    assert google_refresh_token_plain(auth.refresh_token) == "first"


def test_a_new_token_is_live_again() -> None:
    """Signing in again brings a token that works."""
    auth = (
        _auth()
        .expire_refresh_token(_CTX)
        .update_refresh_token(_CTX, google_refresh_token("second"))
    )

    assert not auth.refresh_token_expired
    assert google_refresh_token_plain(auth.refresh_token) == "second"


def test_a_revoked_token_is_cleared_and_expired() -> None:
    """Nothing is kept of a token the user took back."""
    auth = _auth().revoke_refresh_token(_CTX, google_refresh_token(""))

    assert auth.refresh_token_expired
    assert google_refresh_token_plain(auth.refresh_token) == ""
