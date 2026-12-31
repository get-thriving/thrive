"""Fixtures for integration tests."""

import os
import re
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
import validators
from jupiter_webapi_client.api.application.init import sync_detailed as init_sync
from jupiter_webapi_client.api.test_helper.remove_all import (
    sync_detailed as remove_all_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.init_args import InitArgs
from jupiter_webapi_client.models.init_result import InitResult
from jupiter_webapi_client.models.remove_all_args import RemoveAllArgs
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature

from itests.helpers import get_parsed_from_response

_FAKE_TOKEN = "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOnRydWUsImlhdCI6MTczNjI5MjEyNH0."  # nosec


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, webui_url: str):
    """Browser context args."""
    return {
        **browser_context_args,
        "ignore_https_errors": True,
        "base_url": webui_url,
    }


@dataclass
class TestUser:
    """A test user."""

    __test__ = False  # pytest will ignore this class

    email: str
    name: str
    password: str

    @staticmethod
    def new_random() -> "TestUser":
        """Create a new random test user."""
        return TestUser(
            email=f"test-{uuid.uuid4()}@example.com",
            name="Test User",
            password="password-123",
        )


@pytest.fixture()
def new_random_user() -> TestUser:
    """Create a new random test user."""
    return TestUser.new_random()


@pytest.fixture()
def an_earlier_user(webapi_url: str) -> Iterator[TestUser]:
    """A user who signed up before the test's own.

    The first user an instance ever has is its admin, and an admin can't close
    their account. A test that closes the account of the user it made would be
    refused if that user were the first, so it asks for this one, which takes
    the role instead. It must be set up before the test's own user.
    """
    earlier = TestUser.new_random()
    init_response = init_sync(
        client=AuthenticatedClient(base_url=webapi_url, token=_FAKE_TOKEN),
        body=InitArgs(
            user_email_address=earlier.email,
            user_name=earlier.name,
            user_timezone="UTC",
            user_feature_flags=[],
            auth_password=earlier.password,
            auth_password_repeat=earlier.password,
            user_birthday="12 Sep",
            user_birth_year=1990,
            workspace_name="Earlier Workspace",
            workspace_root_aspect_name="Root Aspect",
            workspace_first_schedule_stream_name="Life",
            workspace_feature_flags=[WorkspaceFeature.TODO_TASK],
        ),
    )
    if init_response.status_code != 200:
        raise Exception(init_response.content)

    earlier_client = AuthenticatedClient(
        base_url=webapi_url,
        token=get_parsed_from_response(InitResult, init_response).auth_token_ext,
    )
    try:
        yield earlier
    finally:
        remove_all_sync(client=earlier_client, body=RemoveAllArgs())


@pytest.fixture(autouse=True, scope="session")
def webui_url() -> str:
    """The URL of the local Web UI server."""
    webui_url = os.getenv("WEBUI_URL")
    if webui_url is None:
        raise Exception("WEBUI_URL is not set")
    if re.match(r"^https?://0[.]0[.]0[.]0(:\d+)?", webui_url) or re.match(
        r"^https?://localhost(:\d+)?", webui_url
    ):
        return webui_url
    validation_result = validators.url(webui_url)
    if validation_result is not True:
        raise Exception(f"Invalid WEBUI_URL '{webui_url}'")
    return webui_url


@pytest.fixture(autouse=True, scope="session")
def webapi_url() -> str:
    """The URL of the local Web API server."""
    webapi_url = os.getenv("WEBAPI_URL")
    if webapi_url is None:
        raise Exception("WEBAPI_URL is not set")
    if re.match(r"^https?://0[.]0[.]0[.]0(:\d+)?", webapi_url) or re.match(
        r"^https?://localhost(:\d+)?", webapi_url
    ):
        return webapi_url
    validation_result = validators.url(webapi_url)
    if validation_result is not True:
        raise Exception(f"Invalid WEBAPI_URL '{webapi_url}'")
    return webapi_url


@pytest.fixture(autouse=True, scope="session")
def api_url() -> str:
    """The URL of the local API server."""
    api_url = os.getenv("API_URL")
    if api_url is None:
        raise Exception("API_URL is not set")
    if re.match(r"^https?://0[.]0[.]0[.]0(:\d+)?", api_url) or re.match(
        r"^https?://localhost(:\d+)?", api_url
    ):
        return api_url
    validation_result = validators.url(api_url)
    if validation_result is not True:
        raise Exception(f"Invalid API_URL '{api_url}'")
    return api_url


@pytest.fixture(autouse=True, scope="session")
def mcp_url() -> str:
    """The URL of the local MCP server."""
    mcp_url = os.getenv("MCP_URL")
    if mcp_url is None:
        raise Exception("MCP_URL is not set")
    if re.match(r"^https?://0[.]0[.]0[.]0(:\d+)?", mcp_url) or re.match(
        r"^https?://localhost(:\d+)?", mcp_url
    ):
        return mcp_url
    validation_result = validators.url(mcp_url)
    if validation_result is not True:
        raise Exception(f"Invalid MCP_URL '{mcp_url}'")
    return mcp_url


@pytest.fixture(autouse=True, scope="session")
def docs_url() -> str:
    """The URL of the local Docs server."""
    docs_url = os.getenv("DOCS_URL")
    if docs_url is None:
        raise Exception("DOCS_URL is not set")
    if re.match(r"^https?://0[.]0[.]0[.]0(:\d+)?", docs_url) or re.match(
        r"^https?://localhost(:\d+)?", docs_url
    ):
        return docs_url
    validation_result = validators.url(docs_url)
    if validation_result is not True:
        raise Exception(f"Invalid DOCS_URL '{docs_url}'")
    return docs_url
