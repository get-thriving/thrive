"""Tests for the auth token."""

import jwt
import pendulum
import pytest
from jupiter.framework.auth.auth_token import (
    AuthToken,
    ExpiredAuthTokenError,
    InvalidAuthTokenError,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp

_SECRET = "a-test-secret-that-is-long-enough"  # nosec B105
_USER = EntityId("7")


def _now() -> Timestamp:
    # Tokens are checked against the wall clock, so they are made at its time.
    return Timestamp.from_unix_timestamp(int(pendulum.now("UTC").timestamp()))


def test_a_long_general_token_lasts_a_month() -> None:
    """The token a user logs in with."""
    now = _now()

    token = AuthToken.new_for_general_long(_SECRET, _USER, now)

    assert token.user_ref_id == _USER
    assert token.issue_time == now
    assert token.expiration_time == Timestamp(now.value.add(months=1))


@pytest.mark.parametrize(
    ("make", "lasts"),
    [
        (AuthToken.new_for_general_short, {"minutes": 1}),
        (AuthToken.new_for_mcp, {"hours": 1}),
        (AuthToken.new_for_progress_reporter, {"minutes": 10}),
    ],
)
def test_each_kind_of_token_lasts_its_own_time(
    make: object, lasts: dict[str, int]
) -> None:
    """Short lived tokens for API calls, MCP sessions and progress updates."""
    now = _now()

    token = make(_SECRET, _USER, now)  # type: ignore[operator]

    assert token.expiration_time == Timestamp(now.value.add(**lasts))


def test_a_general_token_reads_back() -> None:
    """What is issued verifies, with the same claims."""
    issued = AuthToken.new_for_general_long(_SECRET, _USER, _now())

    read = AuthToken.from_raw_general(_SECRET, issued.auth_token_str)

    assert read == issued


def test_an_mcp_token_is_a_general_one() -> None:
    """MCP sessions act as the user does."""
    issued = AuthToken.new_for_mcp(_SECRET, _USER, _now())

    assert AuthToken.from_raw_general(_SECRET, issued.auth_token_str) == issued


def test_a_progress_reporter_token_reads_back_only_as_one() -> None:
    """A token for progress updates cannot be used to change things."""
    issued = AuthToken.new_for_progress_reporter(_SECRET, _USER, _now())

    assert AuthToken.from_raw_progress_reporter(_SECRET, issued.auth_token_str) == (
        issued
    )
    with pytest.raises(InvalidAuthTokenError):
        AuthToken.from_raw_general(_SECRET, issued.auth_token_str)


def test_a_general_token_is_not_a_progress_reporter_one() -> None:
    """The audiences are kept apart both ways."""
    issued = AuthToken.new_for_general_long(_SECRET, _USER, _now())

    with pytest.raises(InvalidAuthTokenError):
        AuthToken.from_raw_progress_reporter(_SECRET, issued.auth_token_str)


def test_a_token_signed_with_another_secret_is_invalid() -> None:
    """Only our own tokens are trusted."""
    issued = AuthToken.new_for_general_long(
        "another-secret-entirely-and-long-enough", _USER, _now()
    )

    with pytest.raises(InvalidAuthTokenError):
        AuthToken.from_raw_general(_SECRET, issued.auth_token_str)


def test_garbage_is_invalid() -> None:
    """A string that is not a token is refused."""
    with pytest.raises(InvalidAuthTokenError):
        AuthToken.from_raw_general(_SECRET, "not.a.token")


def test_an_expired_token_is_refused_as_expired() -> None:
    """The caller can tell an old token from a fake one."""
    long_ago = Timestamp(_now().value.subtract(hours=1))
    issued = AuthToken.new_for_general_short(_SECRET, _USER, long_ago)

    with pytest.raises(ExpiredAuthTokenError):
        AuthToken.from_raw_general(_SECRET, issued.auth_token_str)


def test_a_token_missing_a_claim_is_invalid() -> None:
    """Every claim we put in is required to come back."""
    now = _now()
    raw = jwt.encode(
        {"iat": now.value, "exp": now.value.add(hours=1), "aud": ["general"]},
        _SECRET,
        "HS256",
    )

    with pytest.raises(InvalidAuthTokenError):
        AuthToken.from_raw_general(_SECRET, raw)


def test_the_token_does_not_show_itself() -> None:
    """Printing a token does not leak it."""
    token = AuthToken.new_for_general_long(_SECRET, _USER, _now())

    assert token.auth_token_str not in str(token)
    assert token.auth_token_str not in repr(token)


def test_to_ext_carries_the_raw_token() -> None:
    """The external form is what is sent to clients."""
    token = AuthToken.new_for_general_long(_SECRET, _USER, _now())

    assert token.to_ext().auth_token_str == token.auth_token_str
