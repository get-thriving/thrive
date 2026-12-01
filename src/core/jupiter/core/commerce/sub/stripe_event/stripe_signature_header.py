"""The `Stripe-Signature` header of a delivery of Stripe's webhook."""

from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import (
    CliRealm,
    EventStoreRealm,
    RealmDecoder,
    RealmEncoder,
    RealmThing,
    WebRealm,
    only_in_realm,
)
from jupiter.framework.value import SecretValue, secret_value

# A header is a timestamp and a few signatures. Anything past this is not one.
_MAX_LENGTH: Final[int] = 1_024


@secret_value
@only_in_realm(CliRealm, WebRealm, EventStoreRealm)
class StripeSignatureHeader(SecretValue):
    """The `Stripe-Signature` header of a delivery: when it was signed, and the signature.

    A delivery without one is refused, so a missing header is not a value of
    this type but a missing argument.
    """

    header_raw: str

    def __post_init__(self) -> None:
        """Check the length."""
        if len(self.header_raw) == 0 or len(self.header_raw) > _MAX_LENGTH:
            raise InputValidationError(
                f"A Stripe signature header has between 1 and {_MAX_LENGTH} characters"
            )


class StripeSignatureHeaderCliDecoder(RealmDecoder[StripeSignatureHeader, CliRealm]):
    """Decode a signature header from the CLI."""

    def decode(self, value: RealmThing) -> StripeSignatureHeader:
        """Decode a signature header from the CLI."""
        if not isinstance(value, str):
            raise InputValidationError(
                f"Expected a Stripe signature header to be a string, got {value}"
            )
        return StripeSignatureHeader(value)


class StripeSignatureHeaderWebDecoder(RealmDecoder[StripeSignatureHeader, WebRealm]):
    """Decode a signature header from the Web."""

    def decode(self, value: RealmThing) -> StripeSignatureHeader:
        """Decode a signature header from the Web."""
        if not isinstance(value, str):
            raise InputValidationError(
                f"Expected a Stripe signature header to be a string, got {value}"
            )
        return StripeSignatureHeader(value)


class StripeSignatureHeaderEventStoreRealmEncoder(
    RealmEncoder[StripeSignatureHeader, EventStoreRealm]
):
    """Encode a signature header for the event store: the body itself is not kept."""

    def encode(self, value: StripeSignatureHeader) -> RealmThing:
        """Encode a signature header for the event store."""
        return "******"
