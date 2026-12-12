"""What a customer sees about a subscription."""

from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import Subscription
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value


@value
class SubscriptionSummary(CompositeValue):
    """What a customer sees about a subscription: what it is for and where it stands."""

    ref_id: EntityId
    stripe_subscription_id: StripeSubscriptionId
    channel: LicenseChannel
    price_lookup_key: PriceLookupKey
    status: SubscriptionStatus
    current_period_end: Timestamp
    cancel_at_period_end: bool
    licensee_name: LicenseeName | None
    last_synced_at: Timestamp

    @staticmethod
    def from_subscription(subscription: Subscription) -> "SubscriptionSummary":
        """Build the summary of a subscription."""
        return SubscriptionSummary(
            ref_id=subscription.ref_id,
            stripe_subscription_id=subscription.stripe_subscription_id,
            channel=subscription.channel,
            price_lookup_key=subscription.price_lookup_key,
            status=subscription.status,
            current_period_end=subscription.current_period_end,
            cancel_at_period_end=subscription.cancel_at_period_end,
            licensee_name=subscription.licensee_name,
            last_synced_at=subscription.last_synced_at,
        )
