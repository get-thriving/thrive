"""Tests for the status of a subscription, as Stripe has it."""

import pytest
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in SubscriptionStatus] == [
        "incomplete",
        "incomplete_expired",
        "trialing",
        "active",
        "past_due",
        "canceled",
        "unpaid",
        "paused",
    ]


@pytest.mark.parametrize("member", list(SubscriptionStatus))
def test_a_value_is_stored_as_itself(member: SubscriptionStatus) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member


def test_only_canceled_and_expired_subscriptions_are_over() -> None:
    """Every other status can still come back to life."""
    assert {s for s in SubscriptionStatus if s.is_over} == {
        SubscriptionStatus.CANCELED,
        SubscriptionStatus.INCOMPLETE_EXPIRED,
    }
