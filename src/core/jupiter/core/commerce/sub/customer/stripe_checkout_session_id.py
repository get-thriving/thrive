"""The id of a Checkout session in Stripe."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH: Final[int] = 255
_ALLOWED: Final[re.Pattern[str]] = re.compile(r"^cs_[A-Za-z0-9_]+$")


@hashable_value
class StripeCheckoutSessionId(AtomicValue[str]):
    """The id of a Checkout session in Stripe, like `cs_test_123`."""

    the_id: str

    def _validate(self) -> None:
        if len(self.the_id) == 0 or len(self.the_id) > _MAX_LENGTH:
            raise InputValidationError(
                f"A Stripe Checkout session id has between 1 and {_MAX_LENGTH} characters"
            )
        if _ALLOWED.match(self.the_id) is None:
            raise InputValidationError(
                "A Stripe Checkout session id starts with cs_ and has only letters, "
                "digits and _"
            )

    def __str__(self) -> str:
        """The string representation."""
        return self.the_id


class StripeCheckoutSessionIdDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[StripeCheckoutSessionId]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: StripeCheckoutSessionId) -> str:
        """Encode to a database primitive."""
        return value.the_id


class StripeCheckoutSessionIdDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[StripeCheckoutSessionId]
):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> StripeCheckoutSessionId:
        """Decode from a raw string."""
        return StripeCheckoutSessionId(primitive.strip())
