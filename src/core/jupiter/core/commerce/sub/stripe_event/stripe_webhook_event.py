"""What commerce needs of an event Stripe pushed."""

from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.stripe_event.stripe_charge_id import StripeChargeId
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class StripeWebhookEvent(CompositeValue):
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
    # The charge the event is about, when it is one that was refunded. On this API
    # version a charge doesn't name its invoice, so whoever acts on it asks Stripe.
    charge_id: StripeChargeId | None
