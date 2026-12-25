"""Tests for what a webhook decides about a delivery."""

from jupiter.framework.service.webhook.webhook_result import WebhookResult


def test_a_delivery_is_accepted_or_refused() -> None:
    """A failure is not a result: it is raised."""
    assert {r.value for r in WebhookResult} == {"accepted", "refused"}
