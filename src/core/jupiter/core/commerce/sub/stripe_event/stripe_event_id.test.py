"""Tests for the id of a Stripe event."""

import pytest
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


@pytest.mark.parametrize("raw", ["evt_1TestEvent"])
def test_an_id_is_stored_and_read_back(raw: str) -> None:
    """As Stripe gave it, without spaces around it."""
    stripe_id = StripeEventId(raw)

    assert str(stripe_id) == raw
    assert stored(stripe_id) == raw
    assert stored_and_read_back(stripe_id) == stripe_id
    assert read(StripeEventId, f" {raw} ") == stripe_id


@pytest.mark.parametrize("raw", ["", "ev_1Test", "evt_", "evt_1/2", "x" * 256])
def test_a_bad_id_is_refused(raw: str) -> None:
    """Empty, with the wrong prefix or other characters, or too long."""
    with pytest.raises(InputValidationError):
        StripeEventId(raw)
