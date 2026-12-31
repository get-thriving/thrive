"""Tests for the plain secret of an API or MCP key."""

import pytest
from jupiter.core.machine_access.key_secret_plain import KeySecretPlain
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm, RealmDecodingError, WebRealm

_SECRET = "0123456789abcdef0123456789abcdef"  # nosec B105 - made up for the test


def test_a_secret_is_32_hex_characters() -> None:
    """And it shows its last four."""
    secret = KeySecretPlain.from_raw(_SECRET)

    assert secret.secret_raw == _SECRET
    assert secret.last_four_digits == "cdef"


@pytest.mark.parametrize(
    "raw", ["", "0123", _SECRET.upper(), _SECRET + "0", "g" * 32, f" {_SECRET[1:]}"]
)
def test_anything_else_is_not_a_secret(raw: str) -> None:
    """Short, long, upper case or not hex."""
    with pytest.raises(InputValidationError):
        KeySecretPlain.from_raw(raw)


def test_generated_secrets_are_valid_and_differ() -> None:
    """Each one fresh."""
    first, second = KeySecretPlain.generate(), KeySecretPlain.generate()

    assert KeySecretPlain.from_raw(first.secret_raw) == first
    assert first != second


def test_a_secret_comes_in_from_the_web() -> None:
    """As its text."""
    assert decoded_in(KeySecretPlain, _SECRET, WebRealm) == KeySecretPlain(_SECRET)


def test_a_secret_is_never_written_to_the_event_store() -> None:
    """Only stars are."""
    assert encoded_in(KeySecretPlain(_SECRET), EventStoreRealm) == "*" * 32


def test_a_secret_from_the_web_is_text() -> None:
    """Anything else is refused."""
    with pytest.raises(RealmDecodingError, match="to be a string"):
        decoded_in(KeySecretPlain, 12, WebRealm)
