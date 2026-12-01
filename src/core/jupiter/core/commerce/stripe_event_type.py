"""The type of an event in Stripe."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH: Final[int] = 255
_ALLOWED: Final[re.Pattern[str]] = re.compile(r"^[a-z0-9_.]+$")


@hashable_value
class StripeEventType(AtomicValue[str]):
    """The type of an event in Stripe, like `invoice.paid`.

    It is an open set, as Stripe adds types over time, so it is not an enum.
    The ones commerce acts on are in `HANDLED_STRIPE_EVENT_TYPES`.
    """

    the_type: str

    def _validate(self) -> None:
        if len(self.the_type) == 0 or len(self.the_type) > _MAX_LENGTH:
            raise InputValidationError(
                f"A Stripe event type has between 1 and {_MAX_LENGTH} characters"
            )
        if _ALLOWED.match(self.the_type) is None:
            raise InputValidationError(
                "A Stripe event type has only lowercase letters, digits, . and _"
            )

    def __str__(self) -> str:
        """The string representation."""
        return self.the_type


class StripeEventTypeDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[StripeEventType]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: StripeEventType) -> str:
        """Encode to a database primitive."""
        return value.the_type


class StripeEventTypeDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[StripeEventType]
):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> StripeEventType:
        """Decode from a raw string."""
        return StripeEventType(primitive.strip())


# The events commerce acts on. The webhook endpoint in infra/terraform.tf asks
# Stripe for exactly these, and a test keeps the two together.
HANDLED_STRIPE_EVENT_TYPES: Final[frozenset[StripeEventType]] = frozenset(
    StripeEventType(raw)
    for raw in (
        "checkout.session.completed",
        "invoice.paid",
        "customer.subscription.updated",
        "customer.subscription.deleted",
        "charge.refunded",
    )
)
