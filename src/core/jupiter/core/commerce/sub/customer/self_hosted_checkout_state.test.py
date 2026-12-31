"""Tests for where a self-hosted purchase is."""

import pytest
from jupiter.core.commerce.sub.customer.self_hosted_checkout_state import (
    SelfHostedCheckoutState,
)
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in SelfHostedCheckoutState] == [
        "not-paid",
        "waiting",
        "ready",
        "refunded",
    ]


@pytest.mark.parametrize("member", list(SelfHostedCheckoutState))
def test_a_value_is_stored_as_itself(member: SelfHostedCheckoutState) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
