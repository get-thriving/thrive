"""Tests for a paid Stripe invoice, as Stripe has it."""

import pytest
from jupiter.core.commerce.testing.commerce_world import invoice
from jupiter.core.commerce.testing.stripe_events import ORIGIN
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_snapshot_keeps_the_period_it_paid_for() -> None:
    """With or without where it was made."""
    stamped = invoice(1, 0, 30, origin=ORIGIN)
    unstamped = invoice(2, 30, 60)

    assert stored_and_read_back(stamped) == stamped
    assert stored_and_read_back(unstamped) == unstamped
    assert stamped.period_start < stamped.period_end


@pytest.mark.parametrize(("start", "end"), [(30, 30), (30, 0)])
def test_a_period_must_end_after_it_starts(start: float, end: float) -> None:
    """An invoice that pays for no time is not one."""
    with pytest.raises(InputValidationError):
        invoice(1, start, end)
