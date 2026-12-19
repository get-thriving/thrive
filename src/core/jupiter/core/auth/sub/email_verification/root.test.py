"""Tests for an attempt to verify a user's email address."""

import pytest
from jupiter.core.auth.sub.email_verification.root import (
    EXPIRES_IN_MINS,
    MAX_RETRIES,
    EmailAttemptVerificationExpiredError,
    EmailVerificationAttempt,
    InvalidEmailAttemptVerificationStateError,
)
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_CODE = VerificationCodePlain("123456")
_WRONG = VerificationCodePlain("654321")
_CTX = make_domain_context(DEFAULT_TEST_TIME)


def _at(minutes: int) -> Timestamp:
    return DEFAULT_TEST_TIME.add_minutes(minutes)


def _sent() -> EmailVerificationAttempt:
    return EmailVerificationAttempt.new_attempt(
        _CTX, user_ref_id=EntityId("1"), code_plain=_CODE
    ).mark_email_sent(_CTX)


def test_a_new_attempt_keeps_only_the_hash_of_its_code() -> None:
    """It is not solved, nor sent, and has had no tries."""
    attempt = EmailVerificationAttempt.new_attempt(
        _CTX, user_ref_id=EntityId("1"), code_plain=_CODE
    )

    assert attempt.user.ref_id == EntityId("1")
    assert attempt.code.check_against(_CODE)
    assert (attempt.retries, attempt.solved, attempt.email_sent) == (0, False, False)


def test_an_attempt_is_active_for_a_while() -> None:
    """Until it expires."""
    attempt = _sent()

    assert attempt.active_at(_at(EXPIRES_IN_MINS - 1))
    assert not attempt.active_at(_at(EXPIRES_IN_MINS))


def test_the_right_code_solves_it() -> None:
    """Once."""
    solved = _sent().attempt_verification(_CTX, _CODE, _at(1))

    assert solved.solved
    with pytest.raises(InvalidEmailAttemptVerificationStateError, match="solved"):
        solved.attempt_verification(_CTX, _CODE, _at(2))


def test_a_wrong_code_counts_against_it_until_it_runs_out_of_tries() -> None:
    """After the last wrong try it is no longer active, and refuses even the right code."""
    attempt = _sent()
    for _ in range(MAX_RETRIES):
        assert attempt.active_at(_at(1))
        attempt = attempt.attempt_verification(_CTX, _WRONG, _at(1))
        assert not attempt.solved

    assert attempt.retries == MAX_RETRIES
    assert not attempt.active_at(_at(1))
    with pytest.raises(EmailAttemptVerificationExpiredError, match="retry limit"):
        attempt.attempt_verification(_CTX, _CODE, _at(1))


def test_an_expired_attempt_refuses_even_the_right_code() -> None:
    """The code is good for a few minutes only."""
    with pytest.raises(EmailAttemptVerificationExpiredError, match="expired"):
        _sent().attempt_verification(_CTX, _CODE, _at(EXPIRES_IN_MINS))


def test_an_attempt_is_tried_only_once_its_email_is_sent() -> None:
    """And its email is sent once."""
    unsent = EmailVerificationAttempt.new_attempt(
        _CTX, user_ref_id=EntityId("1"), code_plain=_CODE
    )

    with pytest.raises(
        InvalidEmailAttemptVerificationStateError, match="not been sent"
    ):
        unsent.attempt_verification(_CTX, _CODE, _at(1))
    with pytest.raises(InvalidEmailAttemptVerificationStateError, match="already sent"):
        _sent().mark_email_sent(_CTX)
    with pytest.raises(InvalidEmailAttemptVerificationStateError, match="solved"):
        _sent().attempt_verification(_CTX, _CODE, _at(1)).mark_email_sent(_CTX)
