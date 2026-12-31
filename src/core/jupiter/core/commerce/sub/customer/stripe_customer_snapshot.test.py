"""Tests for a Stripe customer, as Stripe has it."""

from jupiter.core.commerce.sub.customer.stripe_customer_snapshot import (
    StripeCustomerSnapshot,
)
from jupiter.core.commerce.testing.stripe_events import CUSTOMER_ID, ORIGIN
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.codecs import stored_and_read_back


def test_a_snapshot_keeps_what_stripe_said() -> None:
    """With or without the email, the name and where it was made."""
    full = StripeCustomerSnapshot(
        customer_id=CUSTOMER_ID,
        email=EmailAddress("ada@example.com"),
        name="Ada Lovelace",
        origin=ORIGIN,
    )
    bare = StripeCustomerSnapshot(
        customer_id=CUSTOMER_ID, email=None, name=None, origin=None
    )

    assert stored_and_read_back(full) == full
    assert stored_and_read_back(bare) == bare
