"""What a subscription is for: a price of the catalog, by its lookup key."""

from typing import Final

from jupiter.core.commerce.sub.subscription.billing_interval import BillingInterval
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.framework.value import EnumValue, enum_value

# What a self-hosted license covers: five users, the same as the initial one.
SELFHOSTED_LICENSE_SEATS: Final[int] = 5
HOSTED_GRACE_DAYS: Final[int] = 15
SELFHOSTED_GRACE_DAYS: Final[int] = 30


@enum_value
class PriceLookupKey(EnumValue):
    """A price of the catalog, by the lookup key it has in Stripe.

    The prices are managed in Terraform (infra/stripe/main.tf), and always
    referred to by lookup key, never by Stripe's id for them. The amounts and
    intervals are there too. What is added here is what the rest of the code
    needs to know of a price: which way it sells, how often it bills, and the
    seats and grace of the licenses it buys.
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

    @property
    def interval(self) -> BillingInterval:
        """How often this price bills."""
        if self == PriceLookupKey.HOSTED_MONTHLY:
            return BillingInterval.MONTHLY
        return BillingInterval.YEARLY

    @property
    def seats(self) -> LicenseSeats:
        """The users a license bought with this price covers."""
        if self.channel == LicenseChannel.HOSTED:
            return LicenseSeats(1)
        return LicenseSeats(SELFHOSTED_LICENSE_SEATS)

    @property
    def grace_days(self) -> LicenseGraceDays:
        """The days a license bought with this price outlives its period.

        Hosted covers Stripe's retry window for a failed payment, so nobody loses
        access while it is still recovering. Self-hosted gets longer, as someone
        has to upload the renewed file by hand.
        """
        if self.channel == LicenseChannel.HOSTED:
            return LicenseGraceDays(HOSTED_GRACE_DAYS)
        return LicenseGraceDays(SELFHOSTED_GRACE_DAYS)
