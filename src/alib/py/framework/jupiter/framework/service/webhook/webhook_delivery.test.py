"""Tests for a webhook delivery."""

import dataclasses

import pytest
from jupiter.framework.service.webhook.webhook_delivery import WebhookDelivery


def test_a_delivery_is_what_arrived_and_cannot_change() -> None:
    """The bytes as they were sent, for the signatures over them."""
    delivery = WebhookDelivery(payload=b'{"a": 1}', headers={"x-sig": "abc"})

    assert delivery.payload == b'{"a": 1}'
    assert delivery.headers["x-sig"] == "abc"
    with pytest.raises(dataclasses.FrozenInstanceError):
        delivery.payload = b"{}"  # type: ignore[misc]
