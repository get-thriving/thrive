"""Tests for the verifier a client proves a PKCE challenge with."""

import pytest
from jupiter.core.machine_access.sub.oauth_grant.pkce_code_verifier import (
    PkceCodeVerifier,
)
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm, RealmDecodingError, WebRealm

_VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"


@pytest.mark.parametrize("raw", [_VERIFIER, "a" * 43, "A-._~" * 25 + "abc"])
def test_a_verifier_is_43_to_128_unreserved_characters(raw: str) -> None:
    """As RFC 7636 says."""
    assert PkceCodeVerifier(raw).verifier_raw == raw


@pytest.mark.parametrize(
    "raw", ["", "a" * 42, "a" * 129, "a" * 42 + "+", "a" * 42 + "="]
)
def test_anything_else_is_not_a_verifier(raw: str) -> None:
    """Too short, too long, or with reserved characters."""
    with pytest.raises(InputValidationError):
        PkceCodeVerifier(raw)


def test_a_verifier_comes_in_from_the_web() -> None:
    """If it is one."""
    assert decoded_in(PkceCodeVerifier, _VERIFIER, WebRealm) == PkceCodeVerifier(
        _VERIFIER
    )


@pytest.mark.parametrize("raw", [12, "short"])
def test_what_is_not_a_verifier_does_not_come_in(raw: object) -> None:
    """As a decoding error."""
    with pytest.raises(RealmDecodingError):
        decoded_in(PkceCodeVerifier, raw, WebRealm)  # type: ignore[arg-type]


def test_a_verifier_is_never_written_to_the_event_store() -> None:
    """Only stars are."""
    assert encoded_in(PkceCodeVerifier(_VERIFIER), EventStoreRealm) == "*" * 16
