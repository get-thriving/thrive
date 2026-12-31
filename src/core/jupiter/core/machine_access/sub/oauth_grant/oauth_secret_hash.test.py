"""Tests for the stored hash of an OAuth code or token."""

import argon2
import pytest
from jupiter.core.machine_access.sub.oauth_grant.oauth_secret_hash import (
    OAuthSecretHash,
)
from jupiter.core.machine_access.sub.oauth_grant.oauth_secret_plain import (
    OAuthSecretPlain,
)
from jupiter.core.testing.codecs import encoded_in, read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm

_SECRET = OAuthSecretPlain("0123456789abcdef0123456789abcdef")
_OTHER = OAuthSecretPlain("fedcba9876543210fedcba9876543210")


def test_a_hash_checks_the_secret_it_was_made_from() -> None:
    """And no other."""
    secret_hash = OAuthSecretHash.from_plain(_SECRET)

    assert secret_hash.check_against(_SECRET)
    assert not secret_hash.check_against(_OTHER)
    assert _SECRET.secret_raw not in secret_hash.hash_raw


def test_a_hash_is_stored_and_read_back() -> None:
    """As its text."""
    secret_hash = OAuthSecretHash.from_plain(_SECRET)

    assert stored(secret_hash) == secret_hash.hash_raw
    assert stored_and_read_back(secret_hash).check_against(_SECRET)


@pytest.mark.parametrize("raw", [12, "", "not-a-hash"])
def test_what_is_not_a_hash_is_not_read(raw: object) -> None:
    """Not text, or not in the argon2 format."""
    with pytest.raises(InputValidationError):
        read(OAuthSecretHash, raw)  # type: ignore[arg-type]


def test_a_hash_with_other_parameters_is_not_read() -> None:
    """Every hash is made with the same profile."""
    weaker = argon2.PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)

    with pytest.raises(InputValidationError, match="standard profile"):
        read(OAuthSecretHash, weaker.hash(_SECRET.secret_raw))


def test_the_event_store_never_sees_the_hash() -> None:
    """Only stars."""
    hashed = OAuthSecretHash.from_plain(OAuthSecretPlain.generate())

    assert encoded_in(hashed, EventStoreRealm) == "*" * 32
