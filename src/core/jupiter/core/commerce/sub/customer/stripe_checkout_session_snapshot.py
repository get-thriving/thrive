"""A Checkout session, as Stripe has it right now."""

from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class StripeCheckoutSessionSnapshot(CompositeValue):
    """A Checkout session, as Stripe has it right now.

    What the store's success page needs to know of the session whose id it was
    handed: whether the buyer paid, what they bought, and which subscription it
    made, which is what the license is looked up by.
    """

    session_id: StripeCheckoutSessionId
    # Whether the buyer finished and the payment went through (or there was
    # nothing to pay).
    is_paid: bool
    subscription_id: StripeSubscriptionId | None
    # What the session was made to sell. None for a session that carries no such
    # note, which is not one we made.
    price_lookup_key: PriceLookupKey | None
    # Where the session was made. None for one that carries no such note.
    origin: StripeOrigin | None
