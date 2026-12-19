"""Tests for the stored hash of a user's password."""

import argon2
import pytest
from jupiter.core.auth.sub.local.password_hash import PasswordHash
from jupiter.core.auth.sub.local.password_new_plain import PasswordNewPlain
from jupiter.core.auth.sub.local.password_plain import PasswordPlain
from jupiter.core.testing.codecs import encoded_in, read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm

_NEW = PasswordNewPlain("correct-horse")


def test_a_hash_checks_the_password_it_was_made_from() -> None:
    """And no other."""
    password_hash = PasswordHash.from_new_plain(_NEW)

    assert password_hash.check_against(PasswordPlain("correct-horse"))
    assert not password_hash.check_against(PasswordPlain("wrong-horse"))
    assert "correct-horse" not in password_hash.password_hash_raw


def test_a_hash_is_stored_and_read_back() -> None:
    """As its text, but never written to the event store."""
    password_hash = PasswordHash.from_new_plain(_NEW)

    assert stored(password_hash) == password_hash.password_hash_raw
    assert stored_and_read_back(password_hash) == password_hash
    assert encoded_in(password_hash, EventStoreRealm) == "***********"


@pytest.mark.parametrize("raw", [None, "", "not-a-hash"])
def test_what_is_not_a_hash_is_refused(raw: str | None) -> None:
    """Empty, or not in the argon2 format."""
    with pytest.raises(InputValidationError):
        PasswordHash.from_raw(raw)


def test_a_hash_with_other_parameters_is_refused() -> None:
    """Every hash is made with the same profile."""
    weaker = argon2.PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)

    with pytest.raises(InputValidationError, match="standard profile"):
        PasswordHash.from_raw(weaker.hash("correct-horse"))


def test_what_is_not_text_is_not_read_as_a_hash() -> None:
    """From the database."""
    with pytest.raises(InputValidationError):
        read(PasswordHash, 12)
