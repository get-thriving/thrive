"""Fixtures for the admin tests: an instance with an admin and a member."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import pytest
from jupiter_webapi_client.api.application.init import sync_detailed as init_sync
from jupiter_webapi_client.api.test_helper.issue_manual_license import (
    sync_detailed as issue_manual_license_sync,
)
from jupiter_webapi_client.api.test_helper.nuke_all import (
    sync_detailed as nuke_all_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.init_args import InitArgs
from jupiter_webapi_client.models.init_result import InitResult
from jupiter_webapi_client.models.issue_manual_license_args import (
    IssueManualLicenseArgs,
)
from jupiter_webapi_client.models.issue_manual_license_result import (
    IssueManualLicenseResult,
)
from jupiter_webapi_client.models.nuke_all_args import NukeAllArgs
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature
from playwright.sync_api import Page

from itests.conftest import TestUser
from itests.helpers import get_parsed_from_response, log_in

_FAKE_TOKEN = "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOnRydWUsImlhdCI6MTczNjI5MjEyNH0."  # nosec


@dataclass
class AdminAndMember:
    """The two users of the instance."""

    admin: TestUser
    member: TestUser
    # What the admin calls the WebAPI with, to make what a person can't from the pages.
    admin_token: str


def _nuke_all(webapi_url: str) -> None:
    guest_client = AuthenticatedClient(base_url=webapi_url, token=_FAKE_TOKEN)
    response = nuke_all_sync(client=guest_client, body=NukeAllArgs())
    assert response.status_code == 200, response.content


def _sign_up(webapi_url: str, user: TestUser, workspace_name: str) -> InitResult:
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
    return get_parsed_from_response(InitResult, response)


@pytest.fixture(autouse=True)
def admin_and_member(webapi_url: str) -> Iterator[AdminAndMember]:
    """An instance with exactly two users: its first, who is the admin, and a member.

    The first user an instance ever has is its admin, and archived users count,
    so the instance is emptied before the admin signs up.
    """
    _nuke_all(webapi_url)
    admin = TestUser.new_random()
    member = TestUser.new_random()
    admin_init = _sign_up(webapi_url, admin, "Admin Workspace")
    _sign_up(webapi_url, member, "Member Workspace")
    try:
        yield AdminAndMember(
            admin=admin, member=member, admin_token=admin_init.auth_token_ext
        )
    finally:
        _nuke_all(webapi_url)


def log_in_as(page: Page, user: TestUser) -> None:
    """Log a user in the way a person would."""
    log_in(page, user.email, user.password)


# What a person who bought a license gets: a file with a token in it.
LICENSE_FILE_SUFFIX = ".thrive-license"


class LicenseFileMaker(Protocol):
    """Makes a license file, with the seats and the days it is asked for."""

    def __call__(
        self,
        *,
        seats: int = 5,
        duration_days: int = 365,
        grace_days: int = 30,
        licensee_name: str | None = "Itest Licensee",
        content: str | None = None,
        name: str | None = None,
    ) -> Path:
        """Make the file: a token signed for it, or `content` as it is."""
        ...


@pytest.fixture()
def make_license_file(
    webapi_url: str, admin_and_member: AdminAndMember, tmp_path: Path
) -> LicenseFileMaker:
    """Make a license file, signed with the key the instance trusts, to upload.

    The instance is the one started for the tests, which signs with the
    development key that every development instance trusts (ADR 0024). No Stripe
    is involved: this is the file a buyer is emailed, made by hand.
    """
    counter = 0

    def make(
        *,
        seats: int = 5,
        duration_days: int = 365,
        grace_days: int = 30,
        licensee_name: str | None = "Itest Licensee",
        content: str | None = None,
        name: str | None = None,
    ) -> Path:
        nonlocal counter
        counter += 1
        if content is None:
            response = issue_manual_license_sync(
                client=AuthenticatedClient(
                    base_url=webapi_url, token=admin_and_member.admin_token
                ),
                body=IssueManualLicenseArgs(
                    seats=seats,
                    duration_days=duration_days,
                    grace_days=grace_days,
                    licensee_name=licensee_name,
                ),
            )
            content = get_parsed_from_response(IssueManualLicenseResult, response).token
        path = tmp_path / f"{name or f'license-{counter}'}{LICENSE_FILE_SUFFIX}"
        path.write_text(content)
        return path

    return make
