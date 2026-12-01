"""The id of an event in Stripe."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH: Final[int] = 255
_ALLOWED: Final[re.Pattern[str]] = re.compile(r"^evt_[A-Za-z0-9_]+$")


@hashable_value
class StripeEventId(AtomicValue[str]):
    """The id of an event in Stripe, like `evt_123`. Stripe may deliver the same one twice."""

    the_id: str

    def _validate(self) -> None:
        if len(self.the_id) == 0 or len(self.the_id) > _MAX_LENGTH:
            raise InputValidationError(
                f"A Stripe event id has between 1 and {_MAX_LENGTH} characters"
            )
        if _ALLOWED.match(self.the_id) is None:
            raise InputValidationError(
                "A Stripe event id starts with evt_ and has only letters, digits and _"
            )

    def __str__(self) -> str:
        """The string representation."""
        return self.the_id


class StripeEventIdDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[StripeEventId]):
    """Encode to a database primitive."""

    def to_primitive(self, value: StripeEventId) -> str:
        """Encode to a database primitive."""
        return value.the_id


class StripeEventIdDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[StripeEventId]):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> StripeEventId:
        """Decode from a raw string."""
        return StripeEventId(primitive.strip())
