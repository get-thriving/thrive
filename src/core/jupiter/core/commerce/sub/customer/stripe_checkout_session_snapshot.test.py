"""Tests for a Stripe Checkout session, as Stripe has it."""

from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.customer.stripe_checkout_session_snapshot import (
    StripeCheckoutSessionSnapshot,
)
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.testing.stripe_events import ORIGIN, SUBSCRIPTION_ID
from jupiter.core.testing.codecs import stored_and_read_back


def test_a_paid_session_names_its_subscription() -> None:
    """What the success page looks the license up by."""
    snapshot = StripeCheckoutSessionSnapshot(
        session_id=StripeCheckoutSessionId("cs_test_a1"),
        is_paid=True,
        subscription_id=SUBSCRIPTION_ID,
        price_lookup_key=PriceLookupKey.SELFHOSTED_YEARLY,
        origin=ORIGIN,
    )

    assert stored_and_read_back(snapshot) == snapshot


def test_a_session_we_did_not_make_carries_no_notes() -> None:
    """No price, no origin, and no subscription while unpaid."""
    snapshot = StripeCheckoutSessionSnapshot(
        session_id=StripeCheckoutSessionId("cs_test_a1"),
        is_paid=False,
        subscription_id=None,
        price_lookup_key=None,
        origin=None,
    )

    assert stored_and_read_back(snapshot) == snapshot
