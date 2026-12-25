"""Tests for signing the state of an OAuth sign in."""

from jupiter.core.auth.oauth_redirect_state_signature import (
    sign_oauth_redirect_state,
    verified_oauth_redirect_state,
)

_SECRET = "the-client-secret"  # nosec B105 - made up for the test


def test_a_signed_state_checks_out() -> None:
    """The payload comes back from a state signed with the same secret."""
    state = sign_oauth_redirect_state("eyJ2IjoxfQ", _SECRET)

    assert state.startswith("eyJ2IjoxfQ.")
    assert verified_oauth_redirect_state(state, _SECRET) == "eyJ2IjoxfQ"


def test_another_secret_does_not() -> None:
    """A state signed by someone else is refused."""
    state = sign_oauth_redirect_state("eyJ2IjoxfQ", "another-secret")

    assert verified_oauth_redirect_state(state, _SECRET) is None


def test_a_changed_payload_does_not() -> None:
    """Swapping the payload under a good signature is refused."""
    signature = sign_oauth_redirect_state("eyJ2IjoxfQ", _SECRET).split(".")[1]

    assert verified_oauth_redirect_state(f"eyJ2IjoyfQ.{signature}", _SECRET) is None


def test_an_unsigned_state_does_not() -> None:
    """The old states, and junk, are refused."""
    assert verified_oauth_redirect_state("eyJ2IjoxfQ", _SECRET) is None
    assert verified_oauth_redirect_state(".abc", _SECRET) is None
    assert verified_oauth_redirect_state("", _SECRET) is None


def test_a_payload_with_a_dot_is_not_signed() -> None:
    """The dot is what sets the signature apart."""
    try:
        sign_oauth_redirect_state("a.b", _SECRET)
    except ValueError:
        return
    raise AssertionError("Expected a ValueError")
