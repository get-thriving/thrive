"""Tests for a Stripe subscription, as Stripe has it."""

from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.commerce.testing.commerce_world import days
from jupiter.core.commerce.testing.stripe_events import (
    CUSTOMER_ID,
    ORIGIN,
    SUBSCRIPTION_ID,
)
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.testing.codecs import stored_and_read_back


def test_a_snapshot_keeps_what_stripe_said() -> None:
    """Ours, with a price and an origin, or someone else's, with neither."""
    ours = StripeSubscriptionSnapshot(
        subscription_id=SUBSCRIPTION_ID,
        customer_id=CUSTOMER_ID,
        status=SubscriptionStatus.ACTIVE,
        price_lookup_key=PriceLookupKey.SELFHOSTED_YEARLY,
        current_period_end=days(365),
        cancel_at_period_end=False,
        licensee_name=LicenseeName("Acme"),
        origin=ORIGIN,
    )
    theirs = StripeSubscriptionSnapshot(
        subscription_id=SUBSCRIPTION_ID,
        customer_id=CUSTOMER_ID,
        status=SubscriptionStatus.CANCELED,
        price_lookup_key=None,
        current_period_end=days(30),
        cancel_at_period_end=True,
        licensee_name=None,
        origin=None,
    )

    assert stored_and_read_back(ours) == ours
    assert stored_and_read_back(theirs) == theirs
