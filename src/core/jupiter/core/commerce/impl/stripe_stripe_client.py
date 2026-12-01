"""The Stripe client that talks to Stripe."""

from typing import Final, cast

import stripe
from jupiter.core.commerce.invalid_stripe_signature_error import (
    InvalidStripeSignatureError,
)
from jupiter.core.commerce.stripe_api_version import STRIPE_API_VERSION
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.stripe_customer_snapshot import StripeCustomerSnapshot
from jupiter.core.commerce.stripe_event_id import StripeEventId
from jupiter.core.commerce.stripe_event_type import StripeEventType
from jupiter.core.commerce.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.stripe_subscription_id import StripeSubscriptionId
from jupiter.core.commerce.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.stripe_webhook_event import StripeWebhookEvent
from jupiter.core.commerce.subscription_status import SubscriptionStatus
from jupiter.framework.base.timestamp import Timestamp

# How old a delivery can be and still be believed, in seconds. Stripe's default.
_SIGNATURE_TOLERANCE_SECONDS: Final[int] = 300


class StripeStripeClient(StripeClient):
    """A Stripe client backed by Stripe's Python SDK, on the pinned API version."""

    def __init__(self, *, api_key: str, webhook_secret: str) -> None:
        """Constructor."""
        self._webhook_secret = webhook_secret
        self._client = stripe.StripeClient(api_key, stripe_version=STRIPE_API_VERSION)

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent:
        """Check the signature of a webhook delivery, and read the event in it."""
        try:
            event = self._client.construct_event(
                payload,
                signature_header,
                self._webhook_secret,
                tolerance=_SIGNATURE_TOLERANCE_SECONDS,
            )
        except (stripe.SignatureVerificationError, ValueError) as err:
            # A body that isn't JSON fails here too, and is as unwelcome.
            raise InvalidStripeSignatureError(str(err)) from err

        data_object = _as_dict(event.data.object.to_dict())
        event_type = str(event.type)
        subscription_id: str | None = None
        invoice_id: str | None = None
        if event_type.startswith("customer.subscription."):
            subscription_id = _id_of(data_object.get("id"))
        elif event_type.startswith("invoice."):
            invoice_id = _id_of(data_object.get("id"))
            parent = _as_dict(data_object.get("parent"))
            details = _as_dict(parent.get("subscription_details"))
            subscription_id = _id_of(details.get("subscription"))
        elif event_type.startswith("checkout.session."):
            subscription_id = _id_of(data_object.get("subscription"))
        # A charge doesn't name its invoice on this API version, so for
        # `charge.refunded` neither is set. Whoever acts on it looks it up.

        return StripeWebhookEvent(
            event_id=StripeEventId(str(event.id)),
            event_type=StripeEventType(event_type),
            subscription_id=(
                None
                if subscription_id is None
                else StripeSubscriptionId(subscription_id)
            ),
            invoice_id=None if invoice_id is None else StripeInvoiceId(invoice_id),
        )

    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        """The subscription as Stripe has it now."""
        subscription = _as_dict(
            (
                await self._client.v1.subscriptions.retrieve_async(str(subscription_id))
            ).to_dict()
        )
        items = _as_list(_as_dict(subscription["items"]).get("data"))
        if len(items) != 1:
            raise ValueError(
                f"Subscription {subscription_id} has {len(items)} items, expected one"
            )
        item = _as_dict(items[0])
        lookup_key = _as_dict(item.get("price")).get("lookup_key")
        return StripeSubscriptionSnapshot(
            subscription_id=subscription_id,
            customer_id=StripeCustomerId(_id_of(subscription.get("customer")) or ""),
            status=SubscriptionStatus(str(subscription["status"])),
            price_lookup_key=None if lookup_key is None else str(lookup_key),
            current_period_end=Timestamp.from_unix_timestamp(
                int(cast(int, item["current_period_end"]))
            ),
            cancel_at_period_end=bool(subscription["cancel_at_period_end"]),
            metadata=_metadata_of(subscription.get("metadata")),
        )

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """The customer as Stripe has it now."""
        customer = _as_dict(
            (await self._client.v1.customers.retrieve_async(str(customer_id))).to_dict()
        )
        email = customer.get("email")
        name = customer.get("name")
        return StripeCustomerSnapshot(
            customer_id=customer_id,
            email=None if email is None else str(email),
            name=None if name is None else str(name),
            metadata=_metadata_of(customer.get("metadata")),
        )


def _as_dict(value: object) -> dict[str, object]:
    """A JSON object as a dict, or an empty one if it isn't there."""
    return cast(dict[str, object], value) if isinstance(value, dict) else {}


def _as_list(value: object) -> list[object]:
    """A JSON array as a list, or an empty one if it isn't there."""
    return cast(list[object], value) if isinstance(value, list) else []


def _id_of(expandable: object) -> str | None:
    """The id of something Stripe sends as an id, or expanded."""
    if expandable is None:
        return None
    if isinstance(expandable, str):
        return expandable
    inner = _as_dict(expandable).get("id")
    return None if inner is None else str(inner)


def _metadata_of(metadata: object) -> dict[str, str]:
    """The metadata of an object as a plain dict."""
    return {str(k): str(v) for k, v in _as_dict(metadata).items()}
