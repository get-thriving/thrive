"""Tests for the environment an instance runs in."""

import pytest
from jupiter.core.env import Env
from jupiter.core.testing.codecs import stored_and_read_back


@pytest.mark.parametrize(
    ("env", "is_development", "is_live"),
    [
        (Env.PRODUCTION, False, True),
        (Env.STAGING, True, True),
        (Env.LOCAL, True, False),
    ],
)
def test_what_each_environment_is(
    env: Env, is_development: bool, is_live: bool
) -> None:
    """Staging is live, and still a place to develop in."""
    assert env.is_development is is_development
    assert env.is_live is is_live


def test_reads_as_its_value() -> None:
    """For the config and the logs."""
    assert str(Env.STAGING) == "staging"


@pytest.mark.parametrize("env", list(Env))
def test_goes_to_the_database_and_back(env: Env) -> None:
    """Each environment is read back as itself."""
    assert stored_and_read_back(env) is env
