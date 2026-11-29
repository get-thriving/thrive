"""The id of a key that signs licenses."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH: Final[int] = 32
_ALLOWED: Final[re.Pattern[str]] = re.compile(r"^[a-z0-9][a-z0-9-]*$")


@hashable_value
class LicenseKid(AtomicValue[str]):
    """The id of a signing key. It is the `kid` in the header of a token."""

    the_kid: str

    def _validate(self) -> None:
        if len(self.the_kid) == 0 or len(self.the_kid) > _MAX_LENGTH:
            raise InputValidationError(
                f"A key id has between 1 and {_MAX_LENGTH} characters"
            )
        if _ALLOWED.match(self.the_kid) is None:
            raise InputValidationError(
                "A key id has only lowercase letters, digits and -"
            )

    def __str__(self) -> str:
        """The string representation."""
        return self.the_kid


class LicenseKidDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[LicenseKid]):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicenseKid) -> str:
        """Encode to a database primitive."""
        return value.the_kid


class LicenseKidDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[LicenseKid]):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> LicenseKid:
        """Decode from a raw string."""
        return LicenseKid(primitive.strip())
