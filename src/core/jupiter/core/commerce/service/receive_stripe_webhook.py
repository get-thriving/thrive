"""Receive a delivery of Stripe's webhook."""

import logging
from collections.abc import Awaitable, Callable

from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.stripe_event.use_case.handle import HandleStripeEventArgs

LOGGER = logging.getLogger(__name__)


class ReceiveStripeWebhookService:
    """Check a delivery of the webhook, and have the event in it handled.

    The route of the WebAPI only reads the request and answers, and the rest is
    here: the signature is over the body exactly as Stripe sent it, so it is
    checked before anything is read from it. A delivery that isn't Stripe's is
    refused. Any other failure is let through, so that the answer is an error
    and Stripe delivers the event again.
    """

    def __init__(
        self,
        stripe_client: StripeClient,
        handle_event: Callable[[HandleStripeEventArgs], Awaitable[object]],
    ) -> None:
        """Constructor."""
        self._stripe_client = stripe_client
        self._handle_event = handle_event

    async def do_it(self, payload: bytes, signature_header: str | None) -> bool:
        """Handle the delivery. False means its signature was not good."""
        try:
            event = self._stripe_client.construct_event(payload, signature_header)
        except StripeClient.InvalidSignatureError:
            LOGGER.warning("Refusing a Stripe webhook delivery with a bad signature")
            return False
        if event is None:
            # Genuine, but not one commerce acts on: nothing to do, and no reason
            # for Stripe to send it again.
            return True
        await self._handle_event(
            HandleStripeEventArgs(
                event_id=event.event_id,
                event_type=event.event_type,
                subscription_id=event.subscription_id,
                invoice_id=event.invoice_id,
            )
        )
        return True
