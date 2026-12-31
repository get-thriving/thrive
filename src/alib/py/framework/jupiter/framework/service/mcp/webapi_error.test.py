"""Tests for the text an MCP tool or resource gives for a failed Web API call."""

from types import SimpleNamespace

from jupiter.framework.service.mcp.webapi_error import describe_webapi_error
from jupiter.framework.testing.sample_web_api_client import ErrorResponse


def test_a_web_api_error_says_its_status_reason_and_detail() -> None:
    """Whichever of them there are."""
    assert (
        describe_webapi_error(404, ErrorResponse("no-book", "No book 7"), b"")
        == "404: no-book: No book 7"
    )
    assert describe_webapi_error(500, None, b"It broke") == "500: It broke"
    assert describe_webapi_error(500, None, b"x" * 600) == "500: " + "x" * 500
    assert (
        describe_webapi_error(400, SimpleNamespace(reason=7, detail="Seven"), b"")
        == "400: 7: Seven"
    )
    validation = [
        SimpleNamespace(loc=["body", "name"], msg="too short"),
        SimpleNamespace(loc=["body", 0], msg="missing"),
    ]
    assert (
        describe_webapi_error(422, SimpleNamespace(detail=validation), b"")
        == "422: body.name: too short; body.0: missing"
    )
