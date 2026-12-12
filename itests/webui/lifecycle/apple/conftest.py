"""Fixtures for Apple lifecycle tests."""

import os

import pytest

_APPLE_AUTH_STRATEGY = "local-google-apple"


@pytest.fixture(scope="session", autouse=True)
def _skip_when_apple_auth_unavailable() -> None:
    """Apple lifecycle tests require the local-google-apple auth blend.

    They need no Apple account: a full sign-in can't be scripted (see
    `helpers.py`), so Apple's page is stubbed, and nothing here logs anyone in.
    """
    if os.getenv("ITEST_AUTH_STRATEGY") != _APPLE_AUTH_STRATEGY:
        pytest.skip(
            "AUTH_PROVIDER is not local-google-apple; Apple lifecycle tests require "
            f"{_APPLE_AUTH_STRATEGY}"
        )
