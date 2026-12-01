"""The Stripe client of a deployment that doesn't sell anything."""

from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.customer.stripe_customer_snapshot import (
    StripeCustomerSnapshot,
)
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_event import (
    StripeWebhookEvent,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)

_OFF = "Commerce is off: COMMERCE is noop"


class NoopStripeClient(StripeClient):
    """A Stripe client for `COMMERCE=noop`: there is no Stripe, so asking fails.

    Nothing that sells reaches it, as those use cases are only offered where
    commerce is on. It is there so that the ports are always complete.
    """

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
        """There are no webhooks when commerce is off."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """There is no Stripe to ask."""
        raise StripeClient.NotConfiguredError(_OFF)
