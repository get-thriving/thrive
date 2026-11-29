"""Fixtures for Google lifecycle tests."""

import os
from collections.abc import Iterator

import pytest
from jupiter_webapi_client.api.test_helper.nuke_all import (
    sync_detailed as nuke_all_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.nuke_all_args import NukeAllArgs

from itests.conftest import TestUser

_FAKE_TOKEN = "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOnRydWUsImlhdCI6MTczNjI5MjEyNH0."  # nosec

_GOOGLE_AUTH_STRATEGY = "local-google-apple"


@pytest.fixture(scope="session", autouse=True)
def _skip_when_google_auth_unavailable() -> None:
    """Google OAuth lifecycle tests require the local-google-apple auth blend."""
    if os.getenv("ITEST_EMAIL_VERIFICATION_STRATEGY") == "verify":
        pytest.skip(
            "EMAIL_VERIFICATION_STRATEGY is verify; Google lifecycle tests require none"
        )
    if os.getenv("ITEST_AUTH_STRATEGY") != _GOOGLE_AUTH_STRATEGY:
        pytest.skip(
            "AUTH_PROVIDER is not local-google-apple; Google lifecycle tests require "
            f"{_GOOGLE_AUTH_STRATEGY}"
        )


@pytest.fixture(scope="session", autouse=True)
def _require_headed_browser() -> None:
    """Google OAuth sign-in is blocked in headless mode; require mise test:int --headed."""
    if os.getenv("ITEST_PLAYWRIGHT_HEADED") != "1":
        pytest.skip(
            "Google OAuth tests require headed mode "
            "(set via mise test:int --headed as ITEST_PLAYWRIGHT_HEADED=1)"
        )


@pytest.fixture(scope="session")
def itest_google_user() -> str:
    """Google account email used for OAuth integration tests."""
    google_user = os.getenv("ITEST_GOOGLE_USER")
    if google_user is None or google_user == "":
        pytest.skip("ITEST_GOOGLE_USER is not set")
    return google_user


@pytest.fixture(scope="session")
def itest_google_pass() -> str:
    """Google account password used for OAuth integration tests."""
    google_pass = os.getenv("ITEST_GOOGLE_PASS")
    if google_pass is None or len(google_pass.strip()) == 0:
        pytest.skip("ITEST_GOOGLE_PASS is not set")
    return google_pass


def _nuke_all(webapi_url: str) -> None:
    guest_client = AuthenticatedClient(base_url=webapi_url, token=_FAKE_TOKEN)
    response = nuke_all_sync(client=guest_client, body=NukeAllArgs())
    assert response.status_code == 200, response.content


@pytest.fixture(autouse=True)
def _nuke_all_around_test(webapi_url: str) -> Iterator[None]:
    """Remove all users and workspaces before and after each test."""
    _nuke_all(webapi_url)
    try:
        yield
    finally:
        _nuke_all(webapi_url)


@pytest.fixture(autouse=True)
def _an_earlier_user_after_nuke(
    _nuke_all_around_test: None, an_earlier_user: TestUser
) -> None:
    """Make the Google user the second of the instance, so not an admin."""
