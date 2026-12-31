"""Tests for an event Stripe pushed to the webhook."""

from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.stripe_event.stripe_charge_id import StripeChargeId
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_event import (
    StripeWebhookEvent,
)
from jupiter.core.commerce.testing.stripe_events import SUBSCRIPTION_ID
from jupiter.core.testing.codecs import stored_and_read_back


def test_an_event_keeps_what_it_is_about() -> None:
    """Its id and type, and the subscription, invoice or charge it names."""
    paid = StripeWebhookEvent(
        event_id=StripeEventId("evt_1Paid"),
        event_type=StripeEventType.INVOICE_PAID,
        subscription_id=SUBSCRIPTION_ID,
        invoice_id=StripeInvoiceId("in_1TestInvoice"),
        charge_id=None,
    )
    refunded = StripeWebhookEvent(
        event_id=StripeEventId("evt_1Refund"),
        event_type=StripeEventType.CHARGE_REFUNDED,
        subscription_id=None,
        invoice_id=None,
        charge_id=StripeChargeId("ch_1TestCharge"),
    )

    assert stored_and_read_back(paid) == paid
    assert stored_and_read_back(refunded) == refunded
