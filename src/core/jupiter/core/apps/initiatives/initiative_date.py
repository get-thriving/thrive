"""The month or quarter an initiative starts or ends in."""

import re
from typing import Final

from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

MIN_YEAR: Final[int] = 1900
MAX_YEAR: Final[int] = 2100

_INITIATIVE_DATE_RE: Final[re.Pattern[str]] = re.compile(
    r"([0-9]{4})-(?:(0[1-9]|1[0-2])|Q([1-4]))"
)


@hashable_value
class InitiativeDate(AtomicValue[str]):
    """A month, such as 2027-07, or a quarter, such as 2027-Q3.

    An initiative runs from the first day of the one it starts in to the last day of
    the one it ends in.
    """

    the_date: str

    def _validate(self) -> None:
        """Validate this value."""
        match = _INITIATIVE_DATE_RE.fullmatch(self.the_date)
        if match is None:
            raise InputValidationError(
                f"Expected a month like 2027-07 or a quarter like 2027-Q3 but was '{self.the_date}'"
            )
        if not MIN_YEAR <= int(match[1]) <= MAX_YEAR:
            raise InputValidationError(
                f"Expected a year between {MIN_YEAR} and {MAX_YEAR} but was {match[1]}"
            )

    @property
    def first_day(self) -> ADate:
        """The first day of the month or quarter."""
        return ADate.from_components(self._year, self._months[0], 1)

    @property
    def last_day(self) -> ADate:
        """The last day of the month or quarter."""
        return ADate.from_components(self._year, self._months[1], 1).end_of("month")

    @property
    def _year(self) -> int:
        return int(self.the_date[:4])

    @property
    def _months(self) -> tuple[int, int]:
        """The first and last month this covers."""
        unit = self.the_date[5:]
        if unit.startswith("Q"):
            last_month = int(unit[1:]) * 3
            return last_month - 2, last_month
        return int(unit), int(unit)

    def __str__(self) -> str:
        """Transform this to a string version."""
        return self.the_date


class InitiativeDateDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[InitiativeDate]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: InitiativeDate) -> Primitive:
        """Encode to a primitive."""
        return value.the_date


class InitiativeDateDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[InitiativeDate]
):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> InitiativeDate:
        """Decode from a raw str."""
        return InitiativeDate(primitive)
