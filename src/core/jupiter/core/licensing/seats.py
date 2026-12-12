"""How many users a license covers."""

from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_SEATS: Final[int] = 10_000


@hashable_value
class LicenseSeats(AtomicValue[int]):
    """How many users a license covers. A hosted license has one."""

    the_seats: int

    def _validate(self) -> None:
        if self.the_seats < 1 or self.the_seats > _MAX_SEATS:
            raise InputValidationError(
                f"Seats are between 1 and {_MAX_SEATS}, not {self.the_seats}"
            )

    def __str__(self) -> str:
        """The string representation."""
        return str(self.the_seats)


class LicenseSeatsDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[LicenseSeats]):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicenseSeats) -> Primitive:
        """Encode to a database primitive."""
        return value.the_seats


class LicenseSeatsDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[LicenseSeats]):
    """Decode from a database primitive."""

    def from_raw_int(self, value: int) -> LicenseSeats:
        """Decode from a raw int."""
        return LicenseSeats(value)
