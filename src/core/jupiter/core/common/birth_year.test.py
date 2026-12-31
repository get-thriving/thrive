"""Tests for the birth year of a person."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.core.common.birth_year import BirthYear
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@given(st.integers(min_value=1901, max_value=2099))
def test_goes_to_the_database_and_back(year: int) -> None:
    """Stored as the number."""
    birth_year = BirthYear.build(year)

    assert stored(birth_year) == year
    assert stored_and_read_back(birth_year) == birth_year
    assert str(birth_year) == str(year)


@pytest.mark.parametrize("year", [1900, 2100, 0, -5])
def test_a_year_out_of_bounds_is_refused(year: int) -> None:
    """Both bounds are left out: 1901 to 2099."""
    with pytest.raises(InputValidationError, match="out of bounds"):
        BirthYear.build(year)


def test_a_stored_year_is_checked_too() -> None:
    """A year out of bounds in the database does not load."""
    with pytest.raises(InputValidationError):
        read(BirthYear, 1850)
