"""A license as text: the signed token."""

from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH: Final[int] = 8000


@hashable_value
class LicenseTokenText(AtomicValue[str]):
    """A signed license, as a JWT in its compact form.

    This is also the content of a `.thrive-license` file. It says nothing
    about whether the signature is good: only `LicenseTokenVerifier` does.
    """

    the_token: str

    def _validate(self) -> None:
        if len(self.the_token) == 0 or len(self.the_token) > _MAX_LENGTH:
            raise InputValidationError("This is not a license")
        if self.the_token.count(".") != 2 or any(c.isspace() for c in self.the_token):
            raise InputValidationError("This is not a license")

    def __str__(self) -> str:
        """The string representation."""
        return self.the_token


class LicenseTokenTextDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[LicenseTokenText]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: LicenseTokenText) -> str:
        """Encode to a database primitive."""
        return value.the_token


class LicenseTokenTextDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[LicenseTokenText]
):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> LicenseTokenText:
        """Decode from a raw string."""
        return LicenseTokenText(primitive.strip())
