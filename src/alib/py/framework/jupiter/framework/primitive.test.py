"""Tests for the primitive types every realm can carry."""

from datetime import date, datetime
from typing import get_args

from jupiter.framework.primitive import Primitive
from pendulum.date import Date
from pendulum.datetime import DateTime


def test_the_primitives_are_none_numbers_strings_and_times() -> None:
    """And nothing else."""
    assert set(get_args(Primitive)) == {
        type(None),
        bool,
        int,
        float,
        str,
        date,
        datetime,
        Date,
        DateTime,
    }
