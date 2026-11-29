"""The id of a license: what ties an installed one to the one that was issued."""

import re
import uuid
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH: Final[int] = 64
_ALLOWED: Final[re.Pattern[str]] = re.compile(r"^[A-Za-z0-9._:-]+$")


@hashable_value
class LicenseJti(AtomicValue[str]):
    """The unique id of a license. It is the `jti` claim of its token."""

    the_jti: str

    def _validate(self) -> None:
        if len(self.the_jti) == 0 or len(self.the_jti) > _MAX_LENGTH:
            raise InputValidationError(
                f"A license id has between 1 and {_MAX_LENGTH} characters"
            )
        if _ALLOWED.match(self.the_jti) is None:
            raise InputValidationError(
                "A license id has only letters, digits and . _ : -"
            )

    @staticmethod
    def new_jti() -> "LicenseJti":
        """Construct a new, random license id."""
        return LicenseJti(str(uuid.uuid4()))

    def __str__(self) -> str:
        """The string representation."""
        return self.the_jti


class LicenseJtiDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[LicenseJti]):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicenseJti) -> str:
        """Encode to a database primitive."""
        return value.the_jti


class LicenseJtiDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[LicenseJti]):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> LicenseJti:
        """Decode from a raw string."""
        return LicenseJti(primitive.strip())
