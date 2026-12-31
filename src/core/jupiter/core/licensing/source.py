"""How a license got into a deployment."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class LicenseSource(EnumValue):
    """How a license got into a deployment."""

    # Given to every new user, and to a new instance, to start with. It is not
    # signed: nothing outside the deployment has to trust it.
    INITIAL = "initial"
    # Installed by commerce, after a payment on Stripe.
    STRIPE = "stripe"
    # Signed by hand, for comps and for testing.
    MANUAL = "manual"
    # A file an admin uploaded to an instance.
    UPLOAD = "upload"
