"""Where a person who wants to subscribe is sent."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class CheckoutDestination(EnumValue):
    """Where a person who wants to subscribe is sent."""

    # A Checkout page, to start a subscription.
    CHECKOUT = "checkout"
    # The customer portal, because they already have a subscription to manage.
    PORTAL = "portal"
