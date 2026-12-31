"""Tests for the OAuth error of the token endpoint."""

from jupiter.framework.service.mcp.oauth_token_error import OAuthTokenError


def test_an_oauth_error_carries_its_code_and_description() -> None:
    """For the client, and in its message for the logs."""
    error = OAuthTokenError("invalid_grant", "Code does not match")

    assert error.error == "invalid_grant"
    assert error.description == "Code does not match"
    assert str(error) == "invalid_grant: Code does not match"
