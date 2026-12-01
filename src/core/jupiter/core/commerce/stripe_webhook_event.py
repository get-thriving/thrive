"""What commerce needs of an event Stripe pushed."""

from dataclasses import dataclass

from jupiter.core.commerce.stripe_event_id import StripeEventId
from jupiter.core.commerce.stripe_event_type import StripeEventType
from jupiter.core.commerce.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.stripe_subscription_id import StripeSubscriptionId


@dataclass(frozen=True)
class StripeWebhookEvent:
    """An event Stripe pushed to the webhook, with its signature checked.

    Only what commerce acts on is kept. The event is a notice that something
    changed: the state itself is always fetched from Stripe afterwards.
    """

    event_id: StripeEventId
    event_type: StripeEventType
    # The subscription the event is about, when it names one.
    subscription_id: StripeSubscriptionId | None
    # The invoice the event is about, when it names one.
    invoice_id: StripeInvoiceId | None
