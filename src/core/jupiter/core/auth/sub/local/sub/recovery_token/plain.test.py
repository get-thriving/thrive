"""Tests for the recovery token a user resets their password with."""

import uuid

import pytest
from jupiter.core.auth.sub.local.sub.recovery_token.plain import RecoveryTokenPlain
from jupiter.core.testing.codecs import encoded_in, read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import EventStoreRealm


def test_a_new_token_is_a_fresh_uuid() -> None:
    """Each one different."""
    first = RecoveryTokenPlain.new_recovery_token()

    assert uuid.UUID(first.token).version == 4
    assert first != RecoveryTokenPlain.new_recovery_token()


def test_a_token_is_written_and_read_back() -> None:
    """As its text, where it is shown to the user."""
    token = RecoveryTokenPlain.new_recovery_token()

    assert stored(token) == token.token
    assert stored_and_read_back(token) == token


@pytest.mark.parametrize("raw", [12, "", "not-a-uuid"])
def test_what_is_not_a_token_is_not_read(raw: object) -> None:
    """Not text, or not a UUID."""
    with pytest.raises(InputValidationError):
        read(RecoveryTokenPlain, raw)  # type: ignore[arg-type]


def test_a_token_is_never_written_to_the_event_store() -> None:
    """Where the mutation records keep the arguments of a password reset."""
    token = RecoveryTokenPlain.new_recovery_token()

    assert encoded_in(token, EventStoreRealm) == "*" * 32
