"""A customer, as Stripe has it right now."""

from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class StripeCustomerSnapshot(CompositeValue):
    """A customer, as Stripe has it right now."""

    customer_id: StripeCustomerId
    # None when Stripe has none, or one we can't read.
    email: EmailAddress | None
    name: str | None
    # Where the customer was made. None for one that carries no such note, which
    # is one made by hand in the Dashboard, or before there was one.
    origin: StripeOrigin | None
