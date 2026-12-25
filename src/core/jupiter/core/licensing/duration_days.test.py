"""Tests for how long a license lasts."""

import pytest
from jupiter.core.licensing.duration_days import LicenseDurationDays
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("days", [1, 3650])
def test_the_bounds_are_allowed(days: int) -> None:
    """Both ends of the range, stored as the number."""
    value = LicenseDurationDays(days)

    assert str(value) == str(days)
    assert stored(value) == days
    assert stored_and_read_back(value) == value


@pytest.mark.parametrize("days", [1 - 1, 3650 + 1])
def test_outside_the_bounds_is_refused(days: int) -> None:
    """One past either end."""
    with pytest.raises(InputValidationError):
        LicenseDurationDays(days)
