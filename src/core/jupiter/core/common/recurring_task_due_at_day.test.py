"""Tests for the day of its period a recurring task is due on."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError

_BOUNDS = {
    RecurringTaskPeriod.DAILY: (0, 0),
    RecurringTaskPeriod.WEEKLY: (1, 7),
    RecurringTaskPeriod.MONTHLY: (1, 31),
    RecurringTaskPeriod.QUARTERLY: (1, 31),
    RecurringTaskPeriod.YEARLY: (1, 31),
}


@pytest.mark.parametrize("period", list(_BOUNDS))
def test_a_period_has_a_first_and_a_last_day(period: RecurringTaskPeriod) -> None:
    """A day has no days in it, a week has seven."""
    first, last = _BOUNDS[period]

    assert RecurringTaskDueAtDay.first_of(period).as_int() == first
    assert RecurringTaskDueAtDay.end_of(period).as_int() == last


@pytest.mark.parametrize("period", list(_BOUNDS))
def test_a_day_outside_the_period_is_refused(period: RecurringTaskPeriod) -> None:
    """One before the first or after the last."""
    first, last = _BOUNDS[period]

    assert RecurringTaskDueAtDay.build(period, last).as_int() == last
    for outside in (first - 1, last + 1):
        with pytest.raises(InputValidationError, match=f"was {outside}"):
            RecurringTaskDueAtDay.build(period, outside)


@given(st.integers(min_value=1, max_value=31))
def test_goes_to_the_database_and_back(day: int) -> None:
    """Stored as the number."""
    due = RecurringTaskDueAtDay.build(RecurringTaskPeriod.MONTHLY, day)

    assert stored(due) == day
    assert stored_and_read_back(due) == due
    assert str(due) == str(day)


def test_what_is_read_is_held_to_the_widest_period() -> None:
    """The database does not say which period a day is of."""
    assert read(RecurringTaskDueAtDay, 31).as_int() == 31
    with pytest.raises(InputValidationError):
        read(RecurringTaskDueAtDay, 32)
