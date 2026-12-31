"""Tests for the period a recurring task repeats over."""

import pytest
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.codecs import stored_and_read_back

_IN_ORDER = [
    RecurringTaskPeriod.DAILY,
    RecurringTaskPeriod.WEEKLY,
    RecurringTaskPeriod.MONTHLY,
    RecurringTaskPeriod.QUARTERLY,
    RecurringTaskPeriod.YEARLY,
]


def test_is_ordered_from_the_shortest() -> None:
    """A day is shorter than a week, and a quarter than a year."""
    assert sorted(reversed(_IN_ORDER)) == _IN_ORDER
    assert RecurringTaskPeriod.MONTHLY < RecurringTaskPeriod.QUARTERLY


@pytest.mark.parametrize("period", _IN_ORDER)
def test_the_higher_and_smaller_periods_are_the_rest_in_order(
    period: RecurringTaskPeriod,
) -> None:
    """Smaller ones come before it, higher ones after, each in order."""
    index = _IN_ORDER.index(period)

    assert period.all_smaller_periods == _IN_ORDER[:index]
    assert period.all_higher_periods == _IN_ORDER[index + 1 :]


def test_does_not_compare_with_something_else() -> None:
    """A period is only ordered among periods."""
    with pytest.raises(Exception, match="Cannot compare a period"):
        assert RecurringTaskPeriod.DAILY < "daily"


@pytest.mark.parametrize("period", _IN_ORDER)
def test_goes_to_the_database_and_back(period: RecurringTaskPeriod) -> None:
    """Each period is read back as itself."""
    assert stored_and_read_back(period) is period
