"""Tests for the id of a Stripe customer."""

import pytest
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", ["cus_TestHosted", "cus_" + "a" * 251])
def test_an_id_is_stored_and_read_back(raw: str) -> None:
    """As Stripe gave it, without spaces around it."""
    stripe_id = StripeCustomerId(raw)

    assert str(stripe_id) == raw
    assert stored(stripe_id) == raw
    assert stored_and_read_back(stripe_id) == stripe_id
    assert read(StripeCustomerId, f" {raw} ") == stripe_id


@pytest.mark.parametrize(
    "raw", ["", "sub_TestHosted", "cus_", "cus_has-dash", "x" * 256, "cus_" + "a" * 252]
)
def test_a_bad_id_is_refused(raw: str) -> None:
    """Empty, with the wrong prefix or other characters, or too long."""
    with pytest.raises(InputValidationError):
        StripeCustomerId(raw)
