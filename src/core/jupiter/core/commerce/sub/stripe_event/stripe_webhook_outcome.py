"""What came of a delivery of Stripe's webhook."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class StripeWebhookOutcome(EnumValue):
    """What came of a delivery of Stripe's webhook whose signature was good."""

    # It was acted on: the mirror is up to date, and the event is noted.
    HANDLED = "handled"
    # It had been acted on already, as Stripe delivers some more than once.
    DUPLICATE = "duplicate"
    # It is of a type commerce doesn't act on.
    IGNORED = "ignored"
