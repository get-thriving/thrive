"""Tests for the Stripe events commerce acts on."""

import pytest
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in StripeEventType] == [
        "checkout.session.completed",
        "invoice.paid",
        "customer.subscription.updated",
        "customer.subscription.deleted",
        "charge.refunded",
    ]


@pytest.mark.parametrize("member", list(StripeEventType))
def test_a_value_is_stored_as_itself(member: StripeEventType) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
