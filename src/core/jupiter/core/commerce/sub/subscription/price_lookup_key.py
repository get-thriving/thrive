"""What a subscription is for: a price of the catalog, by its lookup key."""

from jupiter.core.licensing.channel import LicenseChannel
from jupiter.framework.value import EnumValue, enum_value


@enum_value
class PriceLookupKey(EnumValue):
    """A price of the catalog, by the lookup key it has in Stripe.

    The prices are managed in Terraform (infra/terraform.tf), and always
    referred to by lookup key, never by Stripe's id for them. The amounts and
    intervals are there too. What is added here is what the rest of the code
    needs to know of a price: which way it sells, and, once licenses start to be
    issued, the seats and grace of the licenses it buys.
    """

    HOSTED_MONTHLY = "hosted_monthly"
    HOSTED_YEARLY = "hosted_yearly"
    SELFHOSTED_YEARLY = "selfhosted_yearly"

    @property
    def channel(self) -> LicenseChannel:
        """Which way this price sells: hosted, or a license for an instance."""
        if self in (PriceLookupKey.HOSTED_MONTHLY, PriceLookupKey.HOSTED_YEARLY):
            return LicenseChannel.HOSTED
        return LicenseChannel.SELF_HOSTED
