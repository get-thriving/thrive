"""Tests for the application's date."""

import datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.framework.base.adate import (
    ADate,
    ADateCliDecoder,
    ADateDatabaseDecoder,
    ADateDatabaseEncoder,
    ADateWebDecoder,
)
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import RealmDecodingError
from pendulum.date import Date

# Far enough from the end of the calendar that the tests can add years and days.
_dates = st.dates(
    min_value=datetime.date(1900, 1, 1), max_value=datetime.date(9000, 12, 31)
)


def test_from_components_builds_the_date() -> None:
    """Year, month and day make the date."""
    the_date = ADate.from_components(2026, 6, 15)

    assert (the_date.year, the_date.month, the_date.day) == (2026, 6, 15)
    assert str(the_date) == "2026-06-15"


def test_from_timestamp_keeps_the_day() -> None:
    """A timestamp gives the day it falls on, in UTC."""
    the_date = ADate.from_timestamp(Timestamp.from_components(2026, 6, 15, 23, 59))

    assert the_date == ADate.from_components(2026, 6, 15)


def test_from_date_takes_a_standard_library_date() -> None:
    """A plain `datetime.date` is turned into a pendulum one."""
    the_date = ADate.from_date(datetime.date(2026, 2, 28))

    assert isinstance(the_date.the_date, Date)
    assert the_date == ADate.from_components(2026, 2, 28)


def test_from_str_reads_a_date() -> None:
    """An ISO date parses."""
    assert ADate.from_str("2026-06-15") == ADate.from_components(2026, 6, 15)


def test_from_str_drops_a_midnight_time() -> None:
    """The databases sometimes give a date with a midnight time on it."""
    assert ADate.from_str("2026-06-15 00:00:00") == ADate.from_components(2026, 6, 15)


@pytest.mark.parametrize("raw", ["2026-02-30", "not-a-date", "2026-13-01"])
def test_from_str_rejects_what_is_not_a_date(raw: str) -> None:
    """Days that do not exist and garbage are input errors."""
    with pytest.raises(InputValidationError):
        ADate.from_str(raw)


def test_end_of_month_and_year() -> None:
    """The end of a month knows about leap years, and of a year is 31 December."""
    in_feb = ADate.from_components(2028, 2, 10)

    assert in_feb.end_of("month") == ADate.from_components(2028, 2, 29)
    assert in_feb.end_of("year") == ADate.from_components(2028, 12, 31)


def test_timestamps_at_the_start_and_end_of_the_day() -> None:
    """A day runs from midnight to the last second before the next one."""
    the_date = ADate.from_components(2026, 6, 15)

    start = the_date.to_timestamp_at_start_of_day()
    end = the_date.to_timestamp_at_end_of_day()

    assert str(start) == "2026-06-15 00:00:00"
    assert str(end) == "2026-06-15 23:59:59"
    assert ADate.from_timestamp(start) == the_date
    assert ADate.from_timestamp(end) == the_date


def test_day_arithmetic() -> None:
    """Days and years move the date, across month and year ends."""
    the_date = ADate.from_components(2026, 12, 31)

    assert the_date.next_day() == ADate.from_components(2027, 1, 1)
    assert the_date.add_days(2) == ADate.from_components(2027, 1, 2)
    assert the_date.subtract_days(31) == ADate.from_components(2026, 11, 30)
    assert the_date.add_years(1) == ADate.from_components(2027, 12, 31)


def test_add_years_from_a_leap_day_lands_on_the_28th() -> None:
    """There is no 29 February in the next year."""
    leap_day = ADate.from_components(2028, 2, 29)

    assert leap_day.add_years(1) == ADate.from_components(2029, 2, 28)


def test_add_months_lands_on_the_last_day_of_a_shorter_month() -> None:
    """There is no 31 February."""
    the_date = ADate.from_components(2026, 11, 30)

    assert the_date.add_months(1) == ADate.from_components(2026, 12, 30)
    assert the_date.add_months(3) == ADate.from_components(2027, 2, 28)


@given(the_date=_dates, days=st.integers(min_value=0, max_value=10_000))
def test_days_since_counts_the_days_between(the_date: datetime.date, days: int) -> None:
    """The count is the same whichever way round."""
    start = ADate.from_date(the_date)
    later = start.add_days(days)

    assert later.days_since(start) == days
    assert start.days_since(later) == days


def test_dates_order_by_day() -> None:
    """Earlier days come first."""
    early = ADate.from_components(2026, 1, 31)
    late = ADate.from_components(2026, 2, 1)

    assert early < late
    assert late >= early
    assert sorted([late, early]) == [early, late]


def test_dates_do_not_compare_with_other_things() -> None:
    """A date is not less than a string."""
    with pytest.raises(Exception, match="Cannot compare"):
        _ = ADate.from_components(2026, 1, 1) < "2026-01-02"


def test_dates_are_hashable() -> None:
    """Equal dates are one key."""
    assert len({ADate.from_components(2026, 1, 1), ADate.from_str("2026-01-01")}) == 1


@given(the_date=_dates)
def test_the_database_codecs_round_trip(the_date: datetime.date) -> None:
    """What the database gets back it reads as the same date."""
    value = ADate.from_date(the_date)

    encoded = ADateDatabaseEncoder().encode(value)

    assert type(encoded) is datetime.date
    assert ADateDatabaseDecoder().decode(encoded) == value


def test_the_database_decoder_reads_strings_and_pendulum_dates() -> None:
    """SQLite gives back strings, pendulum dates come from the domain."""
    expected = ADate.from_components(2026, 6, 15)

    assert ADateDatabaseDecoder().decode("2026-06-15") == expected
    assert ADateDatabaseDecoder().decode(Date(2026, 6, 15)) == expected


def test_the_database_decoder_rejects_other_things() -> None:
    """A number is not a date."""
    with pytest.raises(RealmDecodingError):
        ADateDatabaseDecoder().decode(20260615)


@pytest.mark.parametrize("decoder", [ADateCliDecoder(), ADateWebDecoder()])
def test_the_cli_and_web_decoders_read_strings_only(
    decoder: ADateCliDecoder | ADateWebDecoder,
) -> None:
    """The cli and the web send dates as text."""
    assert decoder.decode("2026-06-15") == ADate.from_components(2026, 6, 15)
    with pytest.raises(RealmDecodingError):
        decoder.decode(datetime.date(2026, 6, 15))
