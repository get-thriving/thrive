"""Tests for the stored hash of a user's recovery token."""

import argon2
import pytest
from jupiter.core.auth.sub.local.sub.recovery_token.hash import RecoveryTokenHash
from jupiter.core.auth.sub.local.sub.recovery_token.plain import RecoveryTokenPlain
from jupiter.core.testing.codecs import encoded_in, read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm

_TOKEN = RecoveryTokenPlain.new_recovery_token()


def test_a_hash_checks_the_token_it_was_made_from() -> None:
    """And no other."""
    token_hash = RecoveryTokenHash.from_plain(_TOKEN)

    assert token_hash.check_against(_TOKEN)
    assert not token_hash.check_against(RecoveryTokenPlain.new_recovery_token())


def test_a_hash_is_stored_and_read_back() -> None:
    """But never written to the event store."""
    token_hash = RecoveryTokenHash.from_plain(_TOKEN)

    assert stored(token_hash) == token_hash.token_hash_raw
    assert stored_and_read_back(token_hash).check_against(_TOKEN)
    assert encoded_in(token_hash, EventStoreRealm) == "***********"


@pytest.mark.parametrize("raw", [12, "not-a-hash"])
def test_what_is_not_a_hash_is_not_read(raw: object) -> None:
    """Not text, or not in the argon2 format."""
    with pytest.raises(InputValidationError):
        read(RecoveryTokenHash, raw)  # type: ignore[arg-type]


def test_a_hash_with_other_parameters_is_not_read() -> None:
    """Every hash is made with the same profile."""
    weaker = argon2.PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)

    with pytest.raises(InputValidationError, match="standard profile"):
        read(RecoveryTokenHash, weaker.hash(_TOKEN.token))
