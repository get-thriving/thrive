"""How long a license that is made by hand lasts."""

from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_DAYS: Final[int] = 3650


@hashable_value
class LicenseDurationDays(AtomicValue[int]):
    """The days a license made by hand lasts, from when it is made."""

    the_days: int

    def _validate(self) -> None:
        if self.the_days < 1 or self.the_days > _MAX_DAYS:
            raise InputValidationError(
                f"A license lasts between 1 and {_MAX_DAYS} days, not {self.the_days}"
            )

    def __str__(self) -> str:
        """The string representation."""
        return str(self.the_days)


class LicenseDurationDaysDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[LicenseDurationDays]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicenseDurationDays) -> Primitive:
        """Encode to a database primitive."""
        return value.the_days


class LicenseDurationDaysDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[LicenseDurationDays]
):
    """Decode from a database primitive."""

    def from_raw_int(self, value: int) -> LicenseDurationDays:
        """Decode from a raw int."""
        return LicenseDurationDays(value)
