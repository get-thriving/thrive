"""Tests for what came of a webhook delivery."""

import pytest
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_outcome import (
    StripeWebhookOutcome,
)
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_the_values() -> None:
    """Exactly these, as the clients know them."""
    assert [v.value for v in StripeWebhookOutcome] == [
        "handled",
        "duplicate",
        "ignored",
    ]


@pytest.mark.parametrize("member", list(StripeWebhookOutcome))
def test_a_value_is_stored_as_itself(member: StripeWebhookOutcome) -> None:
    """And read back."""
    assert stored(member) == member.value
    assert stored_and_read_back(member) is member
