"""The Stripe client that talks to Stripe."""

from typing import Final, cast

import stripe
from jupiter.core.commerce.stripe_api_version import STRIPE_API_VERSION
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.customer.stripe_customer_snapshot import (
    StripeCustomerSnapshot,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_event import (
    StripeWebhookEvent,
)
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.common.email_address import (
    EmailAddress,
    EmailAddressDatabaseDecoder,
)
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError

# How old a delivery can be and still be believed, in seconds. Stripe's default.
_SIGNATURE_TOLERANCE_SECONDS: Final[int] = 300

# What the metadata of a subscription calls the name a license is made out to.
LICENSEE_NAME_METADATA_KEY: Final[str] = "licensee_name"


class StripeStripeClient(StripeClient):
    """A Stripe client backed by Stripe's Python SDK, on the pinned API version."""

    def __init__(self, *, api_key: str, webhook_secret: str) -> None:
        """Constructor."""
        self._webhook_secret = webhook_secret
        self._client = stripe.StripeClient(api_key, stripe_version=STRIPE_API_VERSION)

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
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
            raise StripeClient.InvalidSignatureError(str(err)) from err
        return _webhook_event_from(
            str(event.id), str(event.type), event.data.object.to_dict()
        )

    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        """The subscription as Stripe has it now."""
        subscription = await self._client.v1.subscriptions.retrieve_async(
            str(subscription_id)
        )
        return _subscription_snapshot_from(subscription.to_dict())

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """The customer as Stripe has it now."""
        customer = await self._client.v1.customers.retrieve_async(str(customer_id))
        return _customer_snapshot_from(customer.to_dict())


def _webhook_event_from(
    event_id: str, event_type: str, data_object: object
) -> StripeWebhookEvent | None:
    """What commerce needs of an event, or None for a type it doesn't act on."""
    try:
        the_type = StripeEventType(event_type)
    except ValueError:
        return None
    body = _as_dict(data_object)
    subscription_id: str | None = None
    invoice_id: str | None = None
    if the_type in (
        StripeEventType.CUSTOMER_SUBSCRIPTION_UPDATED,
        StripeEventType.CUSTOMER_SUBSCRIPTION_DELETED,
    ):
        subscription_id = _id_of(body.get("id"))
    elif the_type == StripeEventType.INVOICE_PAID:
        invoice_id = _id_of(body.get("id"))
        parent = _as_dict(body.get("parent"))
        details = _as_dict(parent.get("subscription_details"))
        subscription_id = _id_of(details.get("subscription"))
    elif the_type == StripeEventType.CHECKOUT_SESSION_COMPLETED:
        subscription_id = _id_of(body.get("subscription"))
    # A charge doesn't name its invoice on this API version, so for
    # `charge.refunded` neither is set. Whoever acts on it looks it up.
    return StripeWebhookEvent(
        event_id=StripeEventId(event_id),
        event_type=the_type,
        subscription_id=(
            None if subscription_id is None else StripeSubscriptionId(subscription_id)
        ),
        invoice_id=None if invoice_id is None else StripeInvoiceId(invoice_id),
    )


def _subscription_snapshot_from(
    subscription_object: object,
) -> StripeSubscriptionSnapshot:
    """A Stripe subscription, as the values commerce works with."""
    subscription = _as_dict(subscription_object)
    items = _as_list(_as_dict(subscription.get("items")).get("data"))
    if len(items) != 1:
        raise ValueError(
            f"Subscription {subscription.get('id')} has {len(items)} items, "
            "expected one"
        )
    item = _as_dict(items[0])
    return StripeSubscriptionSnapshot(
        subscription_id=StripeSubscriptionId(str(subscription["id"])),
        customer_id=StripeCustomerId(_id_of(subscription.get("customer")) or ""),
        status=SubscriptionStatus(str(subscription["status"])),
        price_lookup_key=_catalog_lookup_key_of(
            _as_dict(item.get("price")).get("lookup_key")
        ),
        current_period_end=Timestamp.from_unix_timestamp(
            int(cast(int, item["current_period_end"]))
        ),
        cancel_at_period_end=bool(subscription["cancel_at_period_end"]),
        licensee_name=_licensee_name_of(
            _as_dict(subscription.get("metadata")).get(LICENSEE_NAME_METADATA_KEY)
        ),
    )


def _customer_snapshot_from(customer_object: object) -> StripeCustomerSnapshot:
    """A Stripe customer, as the values commerce works with."""
    customer = _as_dict(customer_object)
    name = customer.get("name")
    return StripeCustomerSnapshot(
        customer_id=StripeCustomerId(str(customer["id"])),
        email=_email_of(customer.get("email")),
        name=None if name is None else str(name),
    )


def _catalog_lookup_key_of(raw: object) -> PriceLookupKey | None:
    """The catalog price with this lookup key, or None if it isn't one of ours."""
    if raw is None:
        return None
    try:
        return PriceLookupKey(str(raw))
    except ValueError:
        return None


def _email_of(raw: object) -> EmailAddress | None:
    """An email Stripe has, or None if there is none we can read."""
    if raw is None:
        return None
    try:
        # The decoder is what validates and normalizes an address.
        return EmailAddressDatabaseDecoder().from_raw_str(str(raw))
    except InputValidationError:
        return None


def _licensee_name_of(raw: object) -> LicenseeName | None:
    """The name a license is made out to, if the subscription says one."""
    if raw is None or str(raw).strip() == "":
        return None
    try:
        return LicenseeName(str(raw).strip())
    except InputValidationError:
        return None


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
