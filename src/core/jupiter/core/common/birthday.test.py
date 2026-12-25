"""Tests for the birthday of a person."""

import calendar

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st
from jupiter.core.common.birthday import (
    Birthday,
    BirthdayDatabaseDecoder,
    BirthdayDatabaseEncoder,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError

_DAYS = st.integers(min_value=1, max_value=31)
_MONTHS = st.integers(min_value=1, max_value=12)


@given(day=_DAYS, month=_MONTHS)
def test_goes_to_the_database_and_back_unchanged(day: int, month: int) -> None:
    """What is stored is what is read back."""
    assume(day <= calendar.monthrange(2000, month)[1])
    birthday = Birthday.build(day, month)

    stored = BirthdayDatabaseEncoder().encode(birthday)

    assert BirthdayDatabaseDecoder().decode(stored) == birthday


def test_is_written_as_day_and_month_name() -> None:
    """It reads as people write it."""
    assert str(Birthday.build(3, 11)) == "3 Nov"


def test_decodes_month_names_in_any_case() -> None:
    """A month name is matched whatever its case."""
    assert BirthdayDatabaseDecoder().decode("3 nov") == Birthday.build(3, 11)


@pytest.mark.parametrize("day", [0, 32, -1])
def test_rejects_a_day_out_of_bounds(day: int) -> None:
    """No month has a day 0 or a day 32."""
    with pytest.raises(InputValidationError):
        Birthday.build(day, 1)


@pytest.mark.parametrize("month", [0, 13])
def test_rejects_a_month_out_of_bounds(month: int) -> None:
    """There are twelve months."""
    with pytest.raises(InputValidationError):
        Birthday.build(1, month)


@pytest.mark.parametrize(
    "raw", ["", "3", "3 Nov 1990", "three Nov", "3 November", "3 Smarch"]
)
def test_rejects_badly_formed_text(raw: str) -> None:
    """Only `<day> <month>` decodes."""
    with pytest.raises(InputValidationError):
        BirthdayDatabaseDecoder().decode(raw)


def test_falls_in_the_year_of_the_given_date() -> None:
    """The birthday for 2026 is on the same day and month in 2026."""
    birthday = Birthday.build(15, 6)

    assert birthday.birthday_in_year(
        ADate.from_components(2026, 1, 1)
    ) == ADate.from_components(2026, 6, 15)


@pytest.mark.parametrize(("day", "month"), [(30, 2), (31, 2), (31, 4), (31, 11)])
def test_rejects_a_day_its_month_does_not_have(day: int, month: int) -> None:
    """There is no 31 February, nor 31 April."""
    with pytest.raises(InputValidationError, match=f"has no day {day}"):
        Birthday.build(day, month)


def test_29_february_is_a_birthday() -> None:
    """Some people are born on it."""
    assert Birthday.build(29, 2) == Birthday(29, 2)


@pytest.mark.parametrize(("year", "day"), [(2028, 29), (2026, 28), (2100, 28)])
def test_29_february_falls_on_the_last_day_of_february(year: int, day: int) -> None:
    """In the years with no 29th, the birthday is on the 28th."""
    assert Birthday.build(29, 2).birthday_in_year(
        ADate.from_components(year, 1, 1)
    ) == ADate.from_components(year, 2, day)


@pytest.mark.parametrize(("raw", "day"), [("31 Feb", 29), ("31 Apr", 30)])
def test_a_stored_day_past_the_end_of_its_month_is_read_as_its_last_day(
    raw: str, day: int
) -> None:
    """Such days were stored before they were refused, and still load."""
    assert BirthdayDatabaseDecoder().decode(raw).day == day
