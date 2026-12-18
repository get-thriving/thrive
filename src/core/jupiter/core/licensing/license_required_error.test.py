"""Tests for the error of having no license in force."""

from jupiter.core.licensing.license_required_error import LicenseRequiredError
from jupiter.framework.errors import InputValidationError


# Being refused for want of a license.
def test_the_refusal_is_not_a_failure() -> None:
    """It is a kind of input validation, so it is not recorded as a crash."""
    assert issubclass(LicenseRequiredError, InputValidationError)
