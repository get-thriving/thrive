"""The port to Stripe."""

import abc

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


class StripeClient(abc.ABC):
    """What commerce asks of Stripe.

    Stripe owns the state, and this is the only place that talks to it. The
    implementations are `stripe` and `noop`, picked by `COMMERCE` (ADR 0024).
    Everything it hands back is a plain value, so that nothing else depends on
    the SDK.
    """

    class InvalidSignatureError(Exception):
        """A webhook delivery doesn't carry a valid Stripe signature."""

    class NotConfiguredError(Exception):
        """Something asked Stripe for anything while `COMMERCE` is `noop`."""

    @abc.abstractmethod
    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
        """Check the signature of a webhook delivery, and read the event in it.

        Raises `InvalidSignatureError` for a body that isn't signed with the
        endpoint's secret, or is too old. Returns None for a genuine event of a
        type commerce doesn't act on.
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
