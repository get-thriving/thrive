"""Tests for the note that a Stripe event was processed."""

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.stripe_event.root import StripeEvent
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def test_an_event_is_noted_as_processed_now() -> None:
    """Its id and type, and when it was processed."""
    event = StripeEvent.new_stripe_event(
        make_domain_context(),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        stripe_event_id=StripeEventId("evt_1"),
        event_type=StripeEventType.INVOICE_PAID,
    )

    assert event.stripe_event_id == StripeEventId("evt_1")
    assert event.event_type == StripeEventType.INVOICE_PAID
    assert event.processed_at == DEFAULT_TEST_TIME
    assert str(event.name) == "Event evt_1"
