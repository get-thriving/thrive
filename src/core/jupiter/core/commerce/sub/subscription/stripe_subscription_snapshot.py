"""A subscription, as Stripe has it right now."""

from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class StripeSubscriptionSnapshot(CompositeValue):
    """A subscription, as Stripe has it right now."""

    subscription_id: StripeSubscriptionId
    customer_id: StripeCustomerId
    status: SubscriptionStatus
    # The catalog price of its one item. None when the item has a price that
    # isn't one of ours: the subscription wasn't made by us.
    price_lookup_key: PriceLookupKey | None
    # The end of the current period. On this API version it is on the item.
    current_period_end: Timestamp
    cancel_at_period_end: bool
    # The name a license is made out to, when the subscription says one.
    licensee_name: LicenseeName | None
    # Where the subscription was made. None for one that carries no such note.
    origin: StripeOrigin | None
