"""The id a device goes by."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

# Wide enough for a UUID, and for a SHA-256 in hexadecimal.
_DEVICE_ID_RE: Final[re.Pattern[str]] = re.compile(r"^[A-Za-z0-9-]{16,64}$")


@hashable_value
class DeviceId(AtomicValue[str]):
    """The id a device goes by, which tells the devices of one user apart.

    It is a label and never a credential: it means something only next to a user who
    is logged in, and knowing one gives nothing (ADR 0031).
    """

    the_id: str

    def _validate(self) -> None:
        """Validate this value."""
        if not _DEVICE_ID_RE.match(self.the_id):
            raise InputValidationError(
                "A device id must be 16 to 64 letters, digits and dashes"
            )

    def __str__(self) -> str:
        """Transform this to a string version."""
        return self.the_id


class DeviceIdDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[DeviceId]):
    """Encode to a database primitive."""

    def to_primitive(self, value: DeviceId) -> Primitive:
        """Encode to a primitive."""
        return value.the_id


class DeviceIdDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[DeviceId]):
    """Decode from a database primitive."""

    def from_raw_str(self, value: str) -> DeviceId:
        """Decode from a raw str."""
        return DeviceId(value)
