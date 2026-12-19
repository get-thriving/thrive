"""Tests for how often a subscription bills."""

import pytest
from jupiter.core.commerce.sub.subscription.billing_interval import BillingInterval
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in BillingInterval] == ["monthly", "yearly"]


@pytest.mark.parametrize("member", list(BillingInterval))
def test_a_value_is_stored_as_itself(member: BillingInterval) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
