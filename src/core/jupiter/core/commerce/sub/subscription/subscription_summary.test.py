"""Tests for what is shown of a subscription."""

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import Subscription
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.commerce.sub.subscription.subscription_summary import (
    SubscriptionSummary,
)
from jupiter.core.commerce.testing.commerce_world import NOW, context_at, days
from jupiter.core.commerce.testing.stripe_events import SUBSCRIPTION_ID
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.entity_id import EntityId


def test_a_summary_is_made_from_a_subscription() -> None:
    """With what Stripe last said of it, and when that was."""
    subscription = Subscription.new_subscription(
        context_at(NOW),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        customer_ref_id=EntityId("5"),
        stripe_subscription_id=SUBSCRIPTION_ID,
        channel=LicenseChannel.SELF_HOSTED,
        price_lookup_key=PriceLookupKey.SELFHOSTED_YEARLY,
        status=SubscriptionStatus.ACTIVE,
        current_period_end=days(365),
        cancel_at_period_end=True,
        licensee_name=LicenseeName("Acme"),
    ).assign_ref_id(EntityId("6"))

    assert SubscriptionSummary.from_subscription(subscription) == SubscriptionSummary(
        ref_id=EntityId("6"),
        stripe_subscription_id=SUBSCRIPTION_ID,
        channel=LicenseChannel.SELF_HOSTED,
        price_lookup_key=PriceLookupKey.SELFHOSTED_YEARLY,
        status=SubscriptionStatus.ACTIVE,
        current_period_end=days(365),
        cancel_at_period_end=True,
        licensee_name=LicenseeName("Acme"),
        last_synced_at=NOW,
    )
