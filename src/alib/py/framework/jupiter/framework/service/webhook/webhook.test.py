"""Tests for the webhook base class."""

import pytest
from jupiter.framework.service.webhook.webhook import Webhook
from jupiter.framework.service.webhook.webhook_delivery import WebhookDelivery
from jupiter.framework.service.webhook.webhook_result import WebhookResult
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SamplePorts,
    SampleServiceProperties,
)


class _AtPath(Webhook[SamplePorts, SampleGlobalProperties, SampleServiceProperties]):
    """A webhook at whatever path it is given."""

    def __init__(self, path: str) -> None:
        self._path = path
        super().__init__(
            SamplePorts(), SampleGlobalProperties(), SampleServiceProperties()
        )

    @property
    def path(self) -> str:
        return self._path

    async def receive(self, delivery: WebhookDelivery) -> WebhookResult:
        return WebhookResult.ACCEPTED


@pytest.mark.parametrize(
    "path", ["/payments", "/payments/provider-webhook", "/a1/b-2/c"]
)
def test_a_webhook_lives_at_a_lowercase_path(path: str) -> None:
    """Segments of lowercase letters, digits and dashes."""
    webhook = _AtPath(path)

    assert webhook.path == path
    assert webhook._ports == SamplePorts()


@pytest.mark.parametrize(
    "path",
    ["", "/", "payments", "/Payments", "/payments/", "/1payments", "/a//b", "/a_b"],
)
def test_a_webhook_refuses_any_other_path(path: str) -> None:
    """So the routes and their names are predictable."""
    with pytest.raises(ValueError, match="Invalid webhook path"):
        _AtPath(path)
