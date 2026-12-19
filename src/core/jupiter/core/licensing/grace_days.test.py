"""Tests for the grace a license has after it ends."""

import pytest
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("days", [0, 365])
def test_the_bounds_are_allowed(days: int) -> None:
    """Both ends of the range, stored as the number."""
    value = LicenseGraceDays(days)

    assert str(value) == str(days)
    assert stored(value) == days
    assert stored_and_read_back(value) == value


@pytest.mark.parametrize("days", [0 - 1, 365 + 1])
def test_outside_the_bounds_is_refused(days: int) -> None:
    """One past either end."""
    with pytest.raises(InputValidationError):
        LicenseGraceDays(days)
