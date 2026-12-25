"""Tests for the producer of auth tokens."""

import pendulum
import pytest
from jupiter.framework.auth.auth_token import InvalidAuthTokenError
from jupiter.framework.auth.auth_token_stamper import AuthTokenStamper
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider

_SECRET = "a-test-secret-that-is-long-enough"  # nosec B105
_USER = EntityId("7")


@pytest.fixture()
def stamper() -> AuthTokenStamper:
    # Tokens are checked against the wall clock, so the stamper runs on it.
    now = Timestamp.from_unix_timestamp(int(pendulum.now("UTC").timestamp()))
    return AuthTokenStamper(_SECRET, FixedTimeProvider(now))


def test_tokens_are_stamped_at_the_time_providers_time(
    stamper: AuthTokenStamper,
) -> None:
    """The issue time is the provider's, not the clock's."""
    the_time = Timestamp.from_components(2026, 6, 15, 9, 0)
    token = AuthTokenStamper(_SECRET, FixedTimeProvider(the_time)).stamp_for_mcp(_USER)

    assert token.issue_time == the_time
    assert token.user_ref_id == _USER


@pytest.mark.parametrize(
    "stamp",
    ["stamp_for_general_long", "stamp_for_general_short", "stamp_for_mcp"],
)
def test_general_tokens_verify_as_general(
    stamper: AuthTokenStamper, stamp: str
) -> None:
    """Every kind of general token verifies for general use cases."""
    token = getattr(stamper, stamp)(_USER)

    assert stamper.verify_auth_token_general(token.to_ext()) == token
    with pytest.raises(InvalidAuthTokenError):
        stamper.verify_auth_token_progress_reporter(token.to_ext())


def test_progress_reporter_tokens_verify_only_for_progress(
    stamper: AuthTokenStamper,
) -> None:
    """A progress token cannot be used for anything else."""
    token = stamper.stamp_for_progress_reporter(_USER)

    assert stamper.verify_auth_token_progress_reporter(token.to_ext()) == token
    with pytest.raises(InvalidAuthTokenError):
        stamper.verify_auth_token_general(token.to_ext())
