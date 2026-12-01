"""What Thrive sells: the prices, and what each one is."""

from jupiter.core.commerce.price_lookup_key import PriceLookupKey
from jupiter.core.licensing.channel import LicenseChannel


def channel_for(price_lookup_key: PriceLookupKey) -> LicenseChannel:
    """Which way a price sells: hosted, or a license for a self-hosted instance.

    The prices themselves, their amounts and intervals, are in
    infra/terraform.tf. The rest of what a price means (the seats and the grace
    of the licenses it buys) is added here when licenses start to be issued.
    """
    if price_lookup_key in (
        PriceLookupKey.HOSTED_MONTHLY,
        PriceLookupKey.HOSTED_YEARLY,
    ):
        return LicenseChannel.HOSTED
    return LicenseChannel.SELF_HOSTED
