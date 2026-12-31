"""Tests for the seats of a license."""

import pytest
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("count", [1, 10_000])
def test_the_bounds_are_allowed(count: int) -> None:
    """Both ends of the range, stored as the number."""
    value = LicenseSeats(count)

    assert str(value) == str(count)
    assert stored(value) == count
    assert stored_and_read_back(value) == value


@pytest.mark.parametrize("count", [1 - 1, 10_000 + 1])
def test_outside_the_bounds_is_refused(count: int) -> None:
    """One past either end."""
    with pytest.raises(InputValidationError):
        LicenseSeats(count)
