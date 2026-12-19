"""Tests for the error of a license that can't be trusted."""

from jupiter.core.licensing.invalid_license_token_error import InvalidLicenseTokenError
from jupiter.framework.errors import InputValidationError


def test_a_bad_license_is_an_input_error() -> None:
    """So the clients show its message to the person who gave it."""
    error = InvalidLicenseTokenError("This license was not signed by us")

    assert isinstance(error, InputValidationError)
    assert str(error) == "This license was not signed by us"
