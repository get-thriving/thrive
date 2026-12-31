"""The birthday of a person."""

import calendar
from typing import Final

from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MONTH_NAME_INDEX: Final[dict[str, int]] = {
    "Jan": 1,
    "Feb": 2,
    "Mar": 3,
    "Apr": 4,
    "May": 5,
    "Jun": 6,
    "Jul": 7,
    "Aug": 8,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dec": 12,
}
_MONTH_INDEX_NAME: Final[dict[int, str]] = {
    i: n for (n, i) in _MONTH_NAME_INDEX.items()
}

# A leap year, so that 29 February is a birthday one can have.
_ANY_LEAP_YEAR: Final[int] = 2000


def _days_in_month(month: int) -> int:
    """The most days the month has, in any year."""
    return calendar.monthrange(_ANY_LEAP_YEAR, month)[1]


@hashable_value
class Birthday(AtomicValue[str]):
    """The birthday of a person."""

    day: int
    month: int

    @staticmethod
    def build(day: int, month: int) -> "Birthday":
        """Construct a new birthday."""
        _ = RecurringTaskDueAtDay.build(RecurringTaskPeriod.MONTHLY, day)
        if month < 1 or month > 12:
            raise InputValidationError(f"Month is out of bounds with value {month}")
        if day > _days_in_month(month):
            raise InputValidationError(
                f"{_MONTH_INDEX_NAME[month]} has no day {day}",
            )
        return Birthday(day, month)

    def birthday_in_year(self, a_date: ADate) -> ADate:
        """Get the birthday of the person in the given year.

        Someone born on 29 February has their birthday on the 28th in the years
        that have no 29th.
        """
        day = min(self.day, calendar.monthrange(a_date.year, self.month)[1])
        return ADate.from_components(a_date.year, self.month, day)

    def __str__(self) -> str:
        """String representation."""
        return f"{self.day} {_MONTH_INDEX_NAME[self.month]}"


class BirthdayDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[Birthday]):
    """Encode to a database primitive."""

    def to_primitive(self, value: Birthday) -> Primitive:
        """Encode to a primitive."""
        return f"{value.day} {_MONTH_INDEX_NAME[value.month]}"


class BirthdayDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[Birthday]):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> Birthday:
        """Decode from a raw string."""
        parts = primitive.strip().split(" ")
        if len(parts) != 2:
            raise InputValidationError(f"Invalid format for birthday '{primitive}'")

        try:
            day = RecurringTaskDueAtDay.build(
                RecurringTaskPeriod.MONTHLY,
                int(parts[0], base=10),
            )
            month = _MONTH_NAME_INDEX[parts[1].capitalize()]
        except ValueError as err:
            raise InputValidationError(
                f"Invalid format for day part of birthday '{primitive}'",
            ) from err
        except KeyError as err:
            raise InputValidationError(
                f"Invalid format for month part of birthday '{primitive}'",
            ) from err

        # Birthdays were stored before days past the end of their month were
        # refused, so one such as 31 Feb is taken as the last day of its month.
        return Birthday.build(min(day.as_int(), _days_in_month(month)), month)
