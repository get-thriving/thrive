"""The Stripe client of a deployment that doesn't sell anything."""

from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.stripe_customer_snapshot import StripeCustomerSnapshot
from jupiter.core.commerce.stripe_not_configured_error import StripeNotConfiguredError
from jupiter.core.commerce.stripe_subscription_id import StripeSubscriptionId
from jupiter.core.commerce.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.stripe_webhook_event import StripeWebhookEvent


class NoopStripeClient(StripeClient):
    """A Stripe client for `COMMERCE=noop`: there is no Stripe, so asking fails.

    Nothing that sells reaches it, as those use cases are only offered where
    commerce is on. It is there so that the ports are always complete.
    """

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent:
        """There are no webhooks when commerce is off."""
        raise StripeNotConfiguredError("Commerce is off: COMMERCE is noop")

    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        """There is no Stripe to ask."""
        raise StripeNotConfiguredError("Commerce is off: COMMERCE is noop")

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """There is no Stripe to ask."""
        raise StripeNotConfiguredError("Commerce is off: COMMERCE is noop")
