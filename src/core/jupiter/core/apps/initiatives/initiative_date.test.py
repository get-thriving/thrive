"""Tests for the month or quarter an initiative starts or ends in."""

import pytest
from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize(
    ("raw", "first_day", "last_day"),
    [
        ("2027-01", "2027-01-01", "2027-01-31"),
        ("2027-02", "2027-02-01", "2027-02-28"),
        ("2028-02", "2028-02-01", "2028-02-29"),
        ("2027-12", "2027-12-01", "2027-12-31"),
        ("2027-Q1", "2027-01-01", "2027-03-31"),
        ("2027-Q2", "2027-04-01", "2027-06-30"),
        ("2027-Q3", "2027-07-01", "2027-09-30"),
        ("2027-Q4", "2027-10-01", "2027-12-31"),
    ],
)
def test_it_covers_whole_months(raw: str, first_day: str, last_day: str) -> None:
    """One for a month, three for a quarter."""
    the_date = InitiativeDate(raw)

    assert str(the_date.first_day) == first_day
    assert str(the_date.last_day) == last_day


@pytest.mark.parametrize("raw", ["2027-07", "2027-Q3"])
def test_it_is_stored_as_it_is_written(raw: str) -> None:
    """And read back the same."""
    the_date = InitiativeDate(raw)

    assert str(the_date) == raw
    assert stored(the_date) == raw
    assert stored_and_read_back(the_date) == the_date


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "2027",
        "2027-00",
        "2027-13",
        "2027-7",
        "2027-07-01",
        "2027-Q0",
        "2027-Q5",
        "2027-q3",
        "2027-07\n",
        "27-07",
    ],
)
def test_anything_else_is_refused(raw: str) -> None:
    """A day and a year alone included."""
    with pytest.raises(InputValidationError, match="Expected a month"):
        read(InitiativeDate, raw)


@pytest.mark.parametrize("raw", ["1899-12", "2101-Q1"])
def test_it_is_near_enough_to_now(raw: str) -> None:
    """In the years a life plan covers."""
    with pytest.raises(InputValidationError, match="Expected a year between"):
        InitiativeDate(raw)
