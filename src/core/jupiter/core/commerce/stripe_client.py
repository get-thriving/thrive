"""The port to Stripe."""

import abc

from jupiter.core.commerce.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.stripe_customer_snapshot import StripeCustomerSnapshot
from jupiter.core.commerce.stripe_subscription_id import StripeSubscriptionId
from jupiter.core.commerce.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.stripe_webhook_event import StripeWebhookEvent


class StripeClient(abc.ABC):
    """What commerce asks of Stripe.

    Stripe owns the state, and this is the only place that talks to it. The
    implementations are `stripe` and `noop`, picked by `COMMERCE` (ADR 0024).
    Everything it hands back is a plain value, so that nothing else depends on
    the SDK.
    """

    @abc.abstractmethod
    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent:
        """Check the signature of a webhook delivery, and read the event in it.

        Raises `InvalidStripeSignatureError` for a body that isn't signed with
        the endpoint's secret, or is too old.
        """

    @abc.abstractmethod
    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        """The subscription as Stripe has it now."""

    @abc.abstractmethod
    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """The customer as Stripe has it now."""
