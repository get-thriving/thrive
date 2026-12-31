"""Tests for the stored hash of an email verification code."""

import argon2
import pytest
from jupiter.core.auth.sub.email_verification.verification_code_hash import (
    VerificationCodeHash,
)
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.testing.codecs import encoded_in, read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm


def test_a_hash_checks_the_code_it_was_made_from() -> None:
    """And no other."""
    code_hash = VerificationCodeHash.from_plain(VerificationCodePlain("123456"))

    assert code_hash.check_against(VerificationCodePlain("123456"))
    assert not code_hash.check_against(VerificationCodePlain("654321"))
    assert "123456" not in code_hash.code_hash_raw


def test_a_hash_is_stored_and_read_back() -> None:
    """As its text, but never written to the event store."""
    code_hash = VerificationCodeHash.from_plain(VerificationCodePlain("123456"))

    assert stored(code_hash) == code_hash.code_hash_raw
    assert stored_and_read_back(code_hash) == code_hash
    assert encoded_in(code_hash, EventStoreRealm) == "******"


@pytest.mark.parametrize("raw", [12, "", "not-a-hash"])
def test_what_is_not_a_hash_is_refused(raw: object) -> None:
    """Not text, or not in the argon2 format."""
    with pytest.raises(InputValidationError):
        read(VerificationCodeHash, raw)  # type: ignore[arg-type]


def test_a_hash_with_other_parameters_is_refused() -> None:
    """Every hash is made with the same profile."""
    weaker = argon2.PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)

    with pytest.raises(InputValidationError, match="standard profile"):
        read(VerificationCodeHash, weaker.hash("123456"))
