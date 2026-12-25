"""Tests for the application's timestamp."""

import datetime

import pendulum
import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.framework.base.timestamp import (
    Timestamp,
    TimestampDatabaseDecoder,
    TimestampDatabaseEncoder,
)
from jupiter.framework.realm.realm import RealmDecodingError
from pendulum.date import Date
from pendulum.tz.timezone import UTC

_unix_seconds = st.integers(min_value=0, max_value=4_000_000_000)


def test_from_components_is_in_utc() -> None:
    """The parts are read as UTC."""
    the_ts = Timestamp.from_components(2026, 6, 15, 9, 30)

    assert str(the_ts) == "2026-06-15 09:30:00"
    assert the_ts.month == 6
    assert the_ts.as_date() == Date(2026, 6, 15)


def test_from_date_and_time_moves_to_utc() -> None:
    """A time in another zone is the same instant in UTC."""
    in_bucharest = pendulum.datetime(2026, 6, 15, 12, 0, tz="Europe/Bucharest")

    the_ts = Timestamp.from_date_and_time(in_bucharest)

    assert str(the_ts) == "2026-06-15 09:00:00"
    assert the_ts.value.timezone_name == "UTC"


def test_from_unix_timestamp() -> None:
    """Zero is the start of 1970."""
    assert str(Timestamp.from_unix_timestamp(0)) == "1970-01-01 00:00:00"


def test_minute_arithmetic() -> None:
    """Minutes move the time, across the day's end."""
    the_ts = Timestamp.from_components(2026, 6, 15, 23, 50)

    assert str(the_ts.add_minutes(20)) == "2026-06-16 00:10:00"
    assert str(the_ts.subtract_minutes(50)) == "2026-06-15 23:00:00"


@given(minutes=st.integers(min_value=0, max_value=1_000_000))
def test_mins_since_counts_the_minutes_between(minutes: int) -> None:
    """The count is the same whichever way round."""
    start = Timestamp.from_components(2026, 6, 15, 9, 0)
    later = start.add_minutes(minutes)

    assert later.mins_since(start) == minutes
    assert start.mins_since(later) == minutes


def test_timestamps_order_by_time() -> None:
    """Earlier times come first."""
    early = Timestamp.from_components(2026, 6, 15, 9, 0)
    late = early.add_minutes(1)

    assert early < late
    assert late >= early


def test_timestamps_do_not_compare_with_other_things() -> None:
    """A timestamp is not less than a string."""
    with pytest.raises(Exception, match="Cannot compare"):
        _ = Timestamp.from_components(2026, 1, 1, 0, 0) < "2026"


@given(seconds=_unix_seconds)
def test_the_database_codecs_round_trip(seconds: int) -> None:
    """The database gets a UTC datetime and gives back the same instant."""
    value = Timestamp.from_unix_timestamp(seconds)

    encoded = TimestampDatabaseEncoder().encode(value)

    assert isinstance(encoded, datetime.datetime)
    assert encoded.utcoffset() == datetime.timedelta(0)
    assert TimestampDatabaseDecoder().decode(encoded) == value


def test_the_database_decoder_reads_strings() -> None:
    """SQLite gives back strings, read as UTC."""
    decoded = TimestampDatabaseDecoder().decode("2026-06-15 09:30:00")

    assert decoded == Timestamp.from_components(2026, 6, 15, 9, 30)


def test_the_database_decoder_reads_pendulum_datetimes() -> None:
    """A pendulum datetime is moved to UTC."""
    decoded = TimestampDatabaseDecoder().decode(
        pendulum.datetime(2026, 6, 15, 9, 30, tz=UTC)
    )

    assert decoded == Timestamp.from_components(2026, 6, 15, 9, 30)


def test_the_database_decoder_reads_a_plain_date_as_its_midnight() -> None:
    """A date is the start of its day."""
    decoded = TimestampDatabaseDecoder().decode(datetime.date(2026, 6, 15))

    assert decoded == Timestamp.from_components(2026, 6, 15, 0, 0)


def test_the_database_decoder_rejects_a_string_that_is_only_a_date() -> None:
    """A timestamp needs a time."""
    with pytest.raises(RealmDecodingError):
        TimestampDatabaseDecoder().decode("2026-06-15")


def test_the_database_decoder_rejects_other_things() -> None:
    """A number is not a timestamp."""
    with pytest.raises(RealmDecodingError):
        TimestampDatabaseDecoder().decode(3)
