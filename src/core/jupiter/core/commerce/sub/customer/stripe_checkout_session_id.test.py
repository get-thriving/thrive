"""Tests for the id of a Stripe Checkout session."""

import pytest
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", ["cs_test_a1B2c3"])
def test_an_id_is_stored_and_read_back(raw: str) -> None:
    """As Stripe gave it, without spaces around it."""
    stripe_id = StripeCheckoutSessionId(raw)

    assert str(stripe_id) == raw
    assert stored(stripe_id) == raw
    assert stored_and_read_back(stripe_id) == stripe_id
    assert read(StripeCheckoutSessionId, f" {raw} ") == stripe_id


@pytest.mark.parametrize("raw", ["", "cus_a1B2c3", "cs_", "cs_a b", "x" * 256])
def test_a_bad_id_is_refused(raw: str) -> None:
    """Empty, with the wrong prefix or other characters, or too long."""
    with pytest.raises(InputValidationError):
        StripeCheckoutSessionId(raw)
