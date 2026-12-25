"""Tests for how a PKCE challenge is made from its verifier."""

from jupiter.core.machine_access.sub.oauth_grant.pkce_code_challenge_method import (
    PkceCodeChallengeMethod,
)
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_only_s256_is_supported() -> None:
    """The plain method protects nothing."""
    assert [method.value for method in PkceCodeChallengeMethod] == ["S256"]


def test_the_method_is_stored_as_its_value() -> None:
    """And read back."""
    assert stored(PkceCodeChallengeMethod.S256) == "S256"
    assert stored_and_read_back(PkceCodeChallengeMethod.S256) is (
        PkceCodeChallengeMethod.S256
    )
