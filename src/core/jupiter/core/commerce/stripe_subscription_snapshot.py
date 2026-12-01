"""A subscription, as Stripe has it right now."""

from dataclasses import dataclass

from jupiter.core.commerce.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.stripe_subscription_id import StripeSubscriptionId
from jupiter.core.commerce.subscription_status import SubscriptionStatus
from jupiter.framework.base.timestamp import Timestamp


@dataclass(frozen=True)
class StripeSubscriptionSnapshot:
    """A subscription, as Stripe has it right now."""

    subscription_id: StripeSubscriptionId
    customer_id: StripeCustomerId
    status: SubscriptionStatus
    # The lookup key of the price of its one item, as a string. It may be one
    # that the catalog doesn't know.
    price_lookup_key: str | None
    # The end of the current period. On this API version it is on the item.
    current_period_end: Timestamp
    cancel_at_period_end: bool
    # What was put on the subscription when it was created.
    metadata: dict[str, str]
