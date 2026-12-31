"""Tests for the month of its period a recurring task is due in."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError

# As the code has them. The WebUI offers months 1 to 3 of a quarter and 1 to 12
# of a year, but here a quarter and a year take any of 1 to 31.
_BOUNDS = {
    RecurringTaskPeriod.DAILY: (0, 0),
    RecurringTaskPeriod.WEEKLY: (1, 6),
    RecurringTaskPeriod.MONTHLY: (1, 31),
    RecurringTaskPeriod.QUARTERLY: (1, 31),
    RecurringTaskPeriod.YEARLY: (1, 31),
}


@pytest.mark.parametrize("period", list(_BOUNDS))
def test_a_period_has_a_first_and_a_last_month(period: RecurringTaskPeriod) -> None:
    """The bounds a month of the period is held to."""
    first, last = _BOUNDS[period]

    assert RecurringTaskDueAtMonth.first_of(period).as_int() == first
    assert RecurringTaskDueAtMonth.end_of(period).as_int() == last


@pytest.mark.parametrize("period", list(_BOUNDS))
def test_a_month_outside_the_period_is_refused(period: RecurringTaskPeriod) -> None:
    """One before the first or after the last."""
    first, last = _BOUNDS[period]

    assert RecurringTaskDueAtMonth.build(period, first).as_int() == first
    for outside in (first - 1, last + 1):
        with pytest.raises(InputValidationError, match=str(period)):
            RecurringTaskDueAtMonth.build(period, outside)


@given(st.integers(min_value=1, max_value=12))
def test_goes_to_the_database_and_back(month: int) -> None:
    """Stored as the number."""
    due = RecurringTaskDueAtMonth.build(RecurringTaskPeriod.YEARLY, month)

    assert stored(due) == month
    assert stored_and_read_back(due) == due
    assert str(due) == str(month)


def test_what_is_read_is_held_to_the_yearly_bounds() -> None:
    """The database does not say which period a month is of."""
    assert read(RecurringTaskDueAtMonth, 31).as_int() == 31
    with pytest.raises(InputValidationError):
        read(RecurringTaskDueAtMonth, 0)
