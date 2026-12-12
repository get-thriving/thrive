"""A paid invoice of a subscription, as Stripe has it."""

from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class StripeInvoiceSnapshot(CompositeValue):
    """A paid invoice of a subscription: what period it paid for.

    The period is that of the subscription lines, leaving out the prorations
    (credits and charges for the time before a plan change), which are not time
    that anybody bought.
    """

    invoice_id: StripeInvoiceId
    subscription_id: StripeSubscriptionId
    period_start: Timestamp
    period_end: Timestamp
    # Where the invoice was stamped as made. None for one that carries no such
    # note, as Stripe makes invoices and doesn't copy the subscription's.
    origin: StripeOrigin | None

    def _validate(self) -> None:
        if not self.period_start < self.period_end:
            raise InputValidationError("An invoice pays for a period that has an end")
