"""Tests for the mirror of a Stripe subscription."""

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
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
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_LATER = DEFAULT_TEST_TIME.add_minutes(60)


def _subscription() -> Subscription:
    return Subscription.new_subscription(
        make_domain_context(),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        customer_ref_id=EntityId("4"),
        stripe_subscription_id=StripeSubscriptionId("sub_1"),
        channel=LicenseChannel.HOSTED,
        price_lookup_key=PriceLookupKey.HOSTED_MONTHLY,
        status=SubscriptionStatus.INCOMPLETE,
        current_period_end=DEFAULT_TEST_TIME.add_minutes(30 * 24 * 60),
        cancel_at_period_end=False,
        licensee_name=None,
    )


def test_a_new_mirror_says_what_stripe_said_when_it_was_read() -> None:
    """Synced when it was made."""
    subscription = _subscription()

    assert subscription.customer_ref_id == EntityId("4")
    assert subscription.status == SubscriptionStatus.INCOMPLETE
    assert subscription.last_synced_at == DEFAULT_TEST_TIME
    assert str(subscription.name) == "Subscription sub_1"


def test_refreshing_takes_everything_stripe_says_now() -> None:
    """A plan change and a cancellation show, and the sync time moves."""
    refreshed = _subscription().refresh(
        make_domain_context(_LATER),
        channel=LicenseChannel.SELF_HOSTED,
        price_lookup_key=PriceLookupKey.SELFHOSTED_YEARLY,
        status=SubscriptionStatus.ACTIVE,
        current_period_end=_LATER.add_minutes(365 * 24 * 60),
        cancel_at_period_end=True,
        licensee_name=LicenseeName("The Smiths"),
    )

    assert refreshed.channel == LicenseChannel.SELF_HOSTED
    assert refreshed.price_lookup_key == PriceLookupKey.SELFHOSTED_YEARLY
    assert refreshed.status == SubscriptionStatus.ACTIVE
    assert refreshed.cancel_at_period_end
    assert str(refreshed.licensee_name) == "The Smiths"
    assert refreshed.last_synced_at == _LATER
    assert refreshed.customer_ref_id == EntityId("4")
