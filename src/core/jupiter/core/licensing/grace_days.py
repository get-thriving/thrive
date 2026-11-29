"""How long a license keeps working after it ends."""

from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_DAYS: Final[int] = 365


@hashable_value
class LicenseGraceDays(AtomicValue[int]):
    """The days a license keeps working after its end, while a renewal is sorted."""

    the_days: int

    def _validate(self) -> None:
        if self.the_days < 0 or self.the_days > _MAX_DAYS:
            raise InputValidationError(
                f"Grace days are between 0 and {_MAX_DAYS}, not {self.the_days}"
            )

    def __str__(self) -> str:
        """The string representation."""
        return str(self.the_days)


class LicenseGraceDaysDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[LicenseGraceDays]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicenseGraceDays) -> Primitive:
        """Encode to a database primitive."""
        return value.the_days


class LicenseGraceDaysDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[LicenseGraceDays]
):
    """Decode from a database primitive."""

    def from_raw_int(self, value: int) -> LicenseGraceDays:
        """Decode from a raw int."""
        return LicenseGraceDays(value)
