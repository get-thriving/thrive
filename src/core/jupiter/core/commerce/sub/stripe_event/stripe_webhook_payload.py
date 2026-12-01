"""The body of a delivery of Stripe's webhook, exactly as Stripe sent it."""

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

# Stripe's events are a few kilobytes. Anything past this is not one.
_MAX_LENGTH: Final[int] = 262_144


@secret_value
@only_in_realm(CliRealm, WebRealm, EventStoreRealm)
class StripeWebhookPayload(SecretValue):
    """The body of a delivery of Stripe's webhook, exactly as Stripe sent it.

    The signature is over these exact bytes, so it is kept as it came and checked
    before anything is read from it. It carries what customers gave Stripe (their
    names and emails), which is why it is never written to the event store.
    """

    payload_raw: str

    def __post_init__(self) -> None:
        """Check the length."""
        if len(self.payload_raw) == 0 or len(self.payload_raw) > _MAX_LENGTH:
            raise InputValidationError(
                f"A Stripe webhook body has between 1 and {_MAX_LENGTH} characters"
            )

    def as_bytes(self) -> bytes:
        """The body as the bytes it was signed as."""
        return self.payload_raw.encode("utf-8")


class StripeWebhookPayloadCliDecoder(RealmDecoder[StripeWebhookPayload, CliRealm]):
    """Decode a webhook body from the CLI."""

    def decode(self, value: RealmThing) -> StripeWebhookPayload:
        """Decode a webhook body from the CLI."""
        if not isinstance(value, str):
            raise InputValidationError(
                f"Expected a Stripe webhook body to be a string, got {value}"
            )
        return StripeWebhookPayload(value)


class StripeWebhookPayloadWebDecoder(RealmDecoder[StripeWebhookPayload, WebRealm]):
    """Decode a webhook body from the Web."""

    def decode(self, value: RealmThing) -> StripeWebhookPayload:
        """Decode a webhook body from the Web."""
        if not isinstance(value, str):
            raise InputValidationError(
                f"Expected a Stripe webhook body to be a string, got {value}"
            )
        return StripeWebhookPayload(value)


class StripeWebhookPayloadEventStoreRealmEncoder(
    RealmEncoder[StripeWebhookPayload, EventStoreRealm]
):
    """Encode a webhook body for the event store: the body itself is not kept."""

    def encode(self, value: StripeWebhookPayload) -> RealmThing:
        """Encode a webhook body for the event store."""
        return "******"
