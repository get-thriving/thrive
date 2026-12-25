"""Tests for the prices Thrive sells."""

import pytest
from jupiter.core.commerce.sub.subscription.billing_interval import BillingInterval
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.seats import LicenseSeats


def test_each_price_knows_which_way_it_sells() -> None:
    assert PriceLookupKey.HOSTED_MONTHLY.channel == LicenseChannel.HOSTED
    assert PriceLookupKey.HOSTED_YEARLY.channel == LicenseChannel.HOSTED
    assert PriceLookupKey.SELFHOSTED_YEARLY.channel == LicenseChannel.SELF_HOSTED


@pytest.mark.parametrize(
    ("key", "interval", "seats", "grace_days"),
    [
        (PriceLookupKey.HOSTED_MONTHLY, BillingInterval.MONTHLY, 1, 15),
        (PriceLookupKey.HOSTED_YEARLY, BillingInterval.YEARLY, 1, 15),
        (PriceLookupKey.SELFHOSTED_YEARLY, BillingInterval.YEARLY, 5, 30),
    ],
)
def test_each_price_knows_how_often_it_bills_and_what_its_license_covers(
    key: PriceLookupKey, interval: BillingInterval, seats: int, grace_days: int
) -> None:
    assert key.interval == interval
    assert key.seats == LicenseSeats(seats)
    assert key.grace_days.the_days == grace_days
