"""Tests for where a buyer is sent to pay."""

import pytest
from jupiter.core.commerce.sub.customer.checkout_destination import CheckoutDestination
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in CheckoutDestination] == ["checkout", "portal"]


@pytest.mark.parametrize("member", list(CheckoutDestination))
def test_a_value_is_stored_as_itself(member: CheckoutDestination) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
