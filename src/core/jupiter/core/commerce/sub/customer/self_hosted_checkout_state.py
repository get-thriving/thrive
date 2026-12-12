"""Where someone's purchase of a self-hosted license stands."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class SelfHostedCheckoutState(EnumValue):
    """Where someone's purchase of a self-hosted license stands."""

    # They didn't finish paying, or the payment didn't go through.
    NOT_PAID = "not-paid"
    # They paid, and the license isn't issued yet: Stripe tells us a moment later.
    WAITING = "waiting"
    # The license is issued, and the file can be had.
    READY = "ready"
    # The payment was given back, so the license was taken back too.
    REFUNDED = "refunded"
