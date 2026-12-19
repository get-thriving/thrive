"""Tests for the server an OAuth grant is for (RFC 8707)."""

import pytest
from jupiter.core.machine_access.sub.oauth_grant.resource import OAuthResource
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize(
    "raw", ["https://mcp.get-thriving.com/mcp", "http://localhost:8004/mcp"]
)
def test_a_resource_is_an_absolute_http_url(raw: str) -> None:
    """Stored as is."""
    resource = OAuthResource(raw)

    assert str(resource) == raw
    assert stored(resource) == raw
    assert stored_and_read_back(resource) == resource


@pytest.mark.parametrize(
    "raw",
    ["", "/mcp", "mcp.get-thriving.com", "ftp://host/mcp", "https://host/mcp#part"],
)
def test_anything_else_is_not_a_resource(raw: str) -> None:
    """Relative, not http(s), or with a fragment."""
    with pytest.raises(InputValidationError):
        OAuthResource(raw)
