"""Fixtures for the admin tests: an instance with an admin and a member."""

from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from jupiter_webapi_client.api.application.init import sync_detailed as init_sync
from jupiter_webapi_client.api.test_helper.nuke_all import (
    sync_detailed as nuke_all_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.init_args import InitArgs
from jupiter_webapi_client.models.nuke_all_args import NukeAllArgs
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature
from playwright.sync_api import Page

from itests.conftest import TestUser

_FAKE_TOKEN = "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOnRydWUsImlhdCI6MTczNjI5MjEyNH0."  # nosec


@dataclass
class AdminAndMember:
    """The two users of the instance."""

    admin: TestUser
    member: TestUser


def _nuke_all(webapi_url: str) -> None:
    guest_client = AuthenticatedClient(base_url=webapi_url, token=_FAKE_TOKEN)
    response = nuke_all_sync(client=guest_client, body=NukeAllArgs())
    assert response.status_code == 200, response.content


def _sign_up(webapi_url: str, user: TestUser, workspace_name: str) -> None:
    guest_client = AuthenticatedClient(base_url=webapi_url, token=_FAKE_TOKEN)
    response = init_sync(
        client=guest_client,
        body=InitArgs(
            user_email_address=user.email,
            user_name=user.name,
            user_timezone="UTC",
            user_feature_flags=[],
            auth_password=user.password,
            auth_password_repeat=user.password,
            user_birthday="12 Sep",
            user_birth_year=1990,
            workspace_name=workspace_name,
            workspace_root_aspect_name="Root Aspect",
            workspace_first_schedule_stream_name="Life",
            workspace_feature_flags=[WorkspaceFeature.TODO_TASK],
        ),
    )
    if response.status_code != 200:
        raise Exception(response.content)


@pytest.fixture(autouse=True)
def admin_and_member(webapi_url: str) -> Iterator[AdminAndMember]:
    """An instance with exactly two users: its first, who is the admin, and a member.

    The first user an instance ever has is its admin, and archived users count,
    so the instance is emptied before the admin signs up.
    """
    _nuke_all(webapi_url)
    admin = TestUser.new_random()
    member = TestUser.new_random()
    _sign_up(webapi_url, admin, "Admin Workspace")
    _sign_up(webapi_url, member, "Member Workspace")
    try:
        yield AdminAndMember(admin=admin, member=member)
    finally:
        _nuke_all(webapi_url)


def log_in_as(page: Page, user: TestUser) -> None:
    """Log a user in the way a person would."""
    page.goto("/app/lifecycle/login/local/login")

    page.locator('input[name="emailAddress"]').fill(user.email)
    page.locator('input[name="password"]').fill(user.password)

    page.locator("#login").locator("button", has_text="Login").click()

    # See the same wait in the other lifecycle tests: the redirect from the
    # login does not carry the cookies unless the test waits for it.
    page.wait_for_url("/app/workspace")
