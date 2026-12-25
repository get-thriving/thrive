"""Tests for the PKCE challenge a client asks for a code with."""

import pytest
from jupiter.core.machine_access.sub.oauth_grant.pkce_code_challenge import (
    PkceCodeChallenge,
)
from jupiter.core.machine_access.sub.oauth_grant.pkce_code_verifier import (
    PkceCodeVerifier,
)
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError

# The example of RFC 7636, appendix B.
_VERIFIER = PkceCodeVerifier("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")
_CHALLENGE = "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_the_challenge_of_a_verifier_is_its_s256_digest() -> None:
    """As in the example of the RFC."""
    assert str(PkceCodeChallenge.from_verifier(_VERIFIER)) == _CHALLENGE


def test_a_challenge_matches_its_verifier_only() -> None:
    """Not another."""
    challenge = PkceCodeChallenge(_CHALLENGE)

    assert challenge.matches(_VERIFIER)
    assert not challenge.matches(PkceCodeVerifier("a" * 43))


@pytest.mark.parametrize(
    "raw", ["", _CHALLENGE[:-1], _CHALLENGE + "A", _CHALLENGE[:-1] + "=", "+" * 43]
)
def test_anything_else_is_not_a_challenge(raw: str) -> None:
    """Not 43 base64url characters, padded, or of another alphabet."""
    with pytest.raises(InputValidationError):
        PkceCodeChallenge(raw)


def test_a_challenge_is_stored_and_read_back() -> None:
    """As its text."""
    challenge = PkceCodeChallenge(_CHALLENGE)

    assert stored(challenge) == _CHALLENGE
    assert stored_and_read_back(challenge) == challenge
