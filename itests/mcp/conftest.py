"""Fixtures for the MCP tests."""

import json
from collections.abc import Iterator
from typing import Any

import pytest
import requests
from jupiter_webapi_client.api.mcp_key.m_cp_key_create import (
    sync_detailed as mcp_key_create_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.mcp_key_create_args import MCPKeyCreateArgs
from jupiter_webapi_client.models.mcp_key_create_result import MCPKeyCreateResult

import itests.api.conftest as api_fixtures
from itests.helpers import get_parsed_from_response

# The user and workspace that the API tests act as, for these ones too.
new_user = api_fixtures.new_user
new_user_and_workspace = api_fixtures.new_user_and_workspace
logged_in_client = api_fixtures.logged_in_client

_PROTOCOL_VERSION = "2025-06-18"


class McpToolError(Exception):
    """What a tool said when it failed."""


class McpSession:
    """A session of an assistant with the MCP service."""

    _url: str
    _http: requests.Session
    _last_id: int

    def __init__(self, url: str) -> None:
        """Start the session."""
        self._url = url
        self._last_id = 0
        self._http = requests.Session()
        # Docker dev terminates TLS with a self-signed cert.
        self._http.verify = False
        self._http.headers["Accept"] = "application/json, text/event-stream"

        self._request(
            "initialize",
            {
                "protocolVersion": _PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "itests", "version": "1"},
            },
        )
        self._http.headers["MCP-Protocol-Version"] = _PROTOCOL_VERSION
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def tools(self) -> dict[str, dict[str, Any]]:  # type: ignore[explicit-any]
        """The tools there are, by name."""
        result = self._request("tools/list", {})
        return {tool["name"]: tool for tool in result["tools"]}

    def call(self, tool: str, **arguments: object) -> Any:  # type: ignore[explicit-any]
        """Call a tool, and return what it answers."""
        result = self._request("tools/call", {"name": tool, "arguments": arguments})
        text = result["content"][0]["text"]
        if result.get("isError"):
            raise McpToolError(text)
        return json.loads(text)

    def close(self) -> None:
        """End the session."""
        self._http.delete(self._url, timeout=10)
        self._http.close()

    def _request(self, method: str, params: dict[str, object]) -> dict[str, Any]:  # type: ignore[explicit-any]
        self._last_id += 1
        response = self._post(
            {
                "jsonrpc": "2.0",
                "id": self._last_id,
                "method": method,
                "params": params,
            }
        )
        session_id = response.headers.get("mcp-session-id")
        if session_id is not None:
            self._http.headers["mcp-session-id"] = session_id
        # The answer is JSON, or the one event of a stream of them.
        body = response.content.decode()
        if response.headers["content-type"].startswith("text/event-stream"):
            body = next(
                line.removeprefix("data: ")
                for line in body.splitlines()
                if line.startswith("data: {")
            )
        answer = json.loads(body)
        if "error" in answer:
            raise McpToolError(answer["error"]["message"])
        result: dict[str, Any] = answer["result"]  # type: ignore[explicit-any]
        return result

    def _post(self, message: dict[str, object]) -> requests.Response:
        response = self._http.post(self._url, json=message, timeout=30)
        response.raise_for_status()
        return response


@pytest.fixture(scope="package")
def mcp_session(
    mcp_url: str,
    logged_in_client: AuthenticatedClient,
) -> Iterator[McpSession]:
    """A session that acts as the test user, through an MCP key."""
    key = get_parsed_from_response(
        MCPKeyCreateResult,
        mcp_key_create_sync(
            client=logged_in_client, body=MCPKeyCreateArgs(name="Test MCP Key")
        ),
    ).mcp_key
    session = McpSession(f"{mcp_url.rstrip('/')}/v1/{key}/mcp")
    try:
        yield session
    finally:
        session.close()
