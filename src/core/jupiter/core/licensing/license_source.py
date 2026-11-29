"""How a license got into a deployment."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class LicenseSource(EnumValue):
    """How a license got into a deployment."""

    # Installed by commerce, after a payment on Stripe.
    STRIPE = "stripe"
    # Signed by hand, for comps and for testing.
    MANUAL = "manual"
    # A file an admin uploaded to an instance.
    UPLOAD = "upload"
