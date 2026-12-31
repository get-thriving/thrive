"""Tests for the headers the MCP server sends and answers with."""

from jupiter.core.testing.global_properties import make_global_properties
from jupiter.mcp.headers import (
    ENV_HEADER,
    HOSTING_HEADER,
    INSTANCE_HEADER,
    UNIVERSE_HEADER,
    VERSION_HEADER,
    build_frontdoor_header,
    build_response_headers,
)


def test_the_response_headers_say_which_instance_answered() -> None:
    """Universe, environment, instance, hosting and version, as the config has them."""
    properties = make_global_properties()

    assert build_response_headers(properties) == {
        UNIVERSE_HEADER: "dev",
        ENV_HEADER: "local",
        INSTANCE_HEADER: "unit-tests",
        HOSTING_HEADER: "local",
        VERSION_HEADER: str(properties.version),
    }


def test_the_front_door_is_the_mcp_server_at_this_version() -> None:
    """The WebAPI is told the requests come from the MCP server, at its version."""
    properties = make_global_properties()

    assert build_frontdoor_header(properties) == f"{properties.version}:mcp:mcp:mcp"
