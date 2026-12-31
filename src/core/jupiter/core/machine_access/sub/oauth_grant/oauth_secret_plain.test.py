"""Tests for a plain OAuth secret: a code or a token."""

import pytest
from jupiter.core.machine_access.sub.oauth_grant.oauth_secret_plain import (
    OAuthSecretPlain,
)
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm, RealmDecodingError, WebRealm

_SECRET = "0123456789abcdef0123456789abcdef"  # nosec B105 - made up for the test


def test_a_secret_is_32_hex_characters() -> None:
    """Generated fresh each time."""
    first, second = OAuthSecretPlain.generate(), OAuthSecretPlain.generate()

    assert OAuthSecretPlain(first.secret_raw) == first
    assert first != second


@pytest.mark.parametrize("raw", ["", "0123", _SECRET.upper(), _SECRET + "0", "g" * 32])
def test_anything_else_is_not_a_secret(raw: str) -> None:
    """Short, long, upper case or not hex."""
    with pytest.raises(InputValidationError):
        OAuthSecretPlain(raw)


def test_a_secret_comes_in_from_the_web() -> None:
    """If it is one."""
    assert decoded_in(OAuthSecretPlain, _SECRET, WebRealm) == OAuthSecretPlain(_SECRET)


@pytest.mark.parametrize("raw", [12, "not-a-secret"])
def test_what_is_not_a_secret_does_not_come_in(raw: object) -> None:
    """As a decoding error, not a validation one."""
    with pytest.raises(RealmDecodingError):
        decoded_in(OAuthSecretPlain, raw, WebRealm)  # type: ignore[arg-type]


def test_a_secret_is_never_written_to_the_event_store() -> None:
    """Only stars are."""
    assert encoded_in(OAuthSecretPlain(_SECRET), EventStoreRealm) == "*" * 32
