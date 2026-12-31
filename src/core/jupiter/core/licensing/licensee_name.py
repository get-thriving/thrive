"""Who a license was bought for."""

from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH: Final[int] = 200


@hashable_value
class LicenseeName(AtomicValue[str]):
    """The name a license is made out to, shown in the app."""

    the_name: str

    def _validate(self) -> None:
        if len(self.the_name) == 0:
            raise InputValidationError("A licensee name cannot be empty")
        if len(self.the_name) > _MAX_LENGTH:
            raise InputValidationError(
                f"A licensee name can have at most {_MAX_LENGTH} characters"
            )

    def __str__(self) -> str:
        """The string representation."""
        return self.the_name


class LicenseeNameDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[LicenseeName]):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicenseeName) -> str:
        """Encode to a database primitive."""
        return value.the_name


class LicenseeNameDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[LicenseeName]):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> LicenseeName:
        """Decode from a raw string."""
        return LicenseeName(primitive.strip())
