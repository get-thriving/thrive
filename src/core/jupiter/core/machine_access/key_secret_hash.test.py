"""Tests for the stored hash of the secret of an API or MCP key."""

import argon2
import pytest
from jupiter.core.machine_access.key_secret_hash import KeySecretHash
from jupiter.core.machine_access.key_secret_plain import KeySecretPlain
from jupiter.core.testing.codecs import encoded_in, read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm

_SECRET = KeySecretPlain("0123456789abcdef0123456789abcdef")
_OTHER = KeySecretPlain("fedcba9876543210fedcba9876543210")


def test_a_hash_checks_the_secret_it_was_made_from() -> None:
    """And no other."""
    secret_hash = KeySecretHash.from_plain(_SECRET)

    assert secret_hash.check_against(_SECRET)
    assert not secret_hash.check_against(_OTHER)
    assert _SECRET.secret_raw not in secret_hash.hash_raw


def test_hashes_of_the_same_secret_are_salted() -> None:
    """So two equal secrets do not show as equal hashes."""
    assert KeySecretHash.from_plain(_SECRET) != KeySecretHash.from_plain(_SECRET)


def test_a_hash_is_stored_and_read_back() -> None:
    """As its text."""
    secret_hash = KeySecretHash.from_plain(_SECRET)

    assert stored(secret_hash) == secret_hash.hash_raw
    assert stored_and_read_back(secret_hash).check_against(_SECRET)


@pytest.mark.parametrize("raw", [None, "", "not-a-hash"])
def test_what_is_not_a_hash_is_refused(raw: str | None) -> None:
    """Empty, or not in the argon2 format."""
    with pytest.raises(InputValidationError):
        KeySecretHash.from_raw(raw)


def test_a_hash_with_other_parameters_is_refused() -> None:
    """Every hash is made with the same profile."""
    weaker = argon2.PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)

    with pytest.raises(InputValidationError, match="standard profile"):
        KeySecretHash.from_raw(weaker.hash(_SECRET.secret_raw))


def test_what_is_not_text_is_not_read_as_a_hash() -> None:
    """From the database."""
    with pytest.raises(InputValidationError):
        read(KeySecretHash, 12)


def test_the_event_store_never_sees_the_hash() -> None:
    """Only stars."""
    hashed = KeySecretHash.from_plain(KeySecretPlain.generate())

    assert encoded_in(hashed, EventStoreRealm) == "*" * 32
