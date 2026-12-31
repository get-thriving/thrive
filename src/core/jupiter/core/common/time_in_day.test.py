"""Tests for a time of day, in hours and minutes."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError

_HOURS = st.integers(min_value=0, max_value=23)
_MINUTES = st.integers(min_value=0, max_value=59)


@given(hour=_HOURS, minute=_MINUTES)
def test_goes_to_the_database_and_back(hour: int, minute: int) -> None:
    """Stored as `hh:mm`."""
    time = TimeInDay.from_parts(hour, minute)

    assert stored(time) == f"{hour:02d}:{minute:02d}"
    assert stored_and_read_back(time) == time


def test_reads_with_leading_zeros() -> None:
    """Nine past nine is `09:09`."""
    assert str(TimeInDay.from_parts(9, 9)) == "09:09"


def test_reads_without_leading_zeros_too() -> None:
    """`9:5` is five past nine."""
    assert read(TimeInDay, "9:5") == TimeInDay.from_parts(9, 5)


@pytest.mark.parametrize(("hour", "minute"), [(24, 0), (-1, 0), (0, 60), (0, -1)])
def test_a_time_out_of_the_day_is_refused(hour: int, minute: int) -> None:
    """Hours run 0 to 23, minutes 0 to 59."""
    with pytest.raises(InputValidationError, match="Invalid"):
        TimeInDay.from_parts(hour, minute)


@pytest.mark.parametrize("raw", ["", "09", "09:00:00", "nine:00", "25:00", "09:60"])
def test_badly_formed_text_is_refused(raw: str) -> None:
    """Only `h:m`, in the day."""
    with pytest.raises(InputValidationError):
        read(TimeInDay, raw)


@given(a=st.tuples(_HOURS, _MINUTES), b=st.tuples(_HOURS, _MINUTES))
def test_is_ordered_through_the_day(a: tuple[int, int], b: tuple[int, int]) -> None:
    """By the hour, then the minute."""
    assert (TimeInDay.from_parts(*a) < TimeInDay.from_parts(*b)) is (a < b)


def test_does_not_compare_with_something_else() -> None:
    """A time is only ordered among times."""
    with pytest.raises(Exception, match="Cannot compare"):
        assert TimeInDay.from_parts(9, 0) < "09:00"
