"""The webhook Stripe pushes its events to (ADR 0024)."""

from http import HTTPStatus

from jupiter.core.commerce.stripe_webhook_route import STRIPE_WEBHOOK_ROUTE
from jupiter.core.config import JupiterGlobalProperties
from jupiter.framework.service.webhook.webhook import Webhook
from jupiter.framework.service.webhook.webhook_delivery import WebhookDelivery
from jupiter.framework.service.webhook.webhook_result import WebhookResult
from jupiter.webhooks.config import JupiterWebhooksPorts, JupiterWebhooksProperties
from jupiter_webapi_client.api.application.receive_stripe_webhook import (
    asyncio_detailed as receive_stripe_webhook,
)
from jupiter_webapi_client.models import ReceiveStripeWebhookArgs

_SIGNATURE_HEADER = "stripe-signature"


class StripeWebhookFailedError(Exception):
    """Raised when the WebAPI failed to take a delivery, so Stripe has to retry."""


class StripeWebhook(
    Webhook[JupiterWebhooksPorts, JupiterGlobalProperties, JupiterWebhooksProperties]
):
    """Hands Stripe's deliveries to the WebAPI, body and signature untouched.

    The signature is over the exact bytes of the body, and the WebAPI is what
    checks it and acts on the event, so nothing is read here. The WebAPI says a
    delivery isn't Stripe's with an input error, which is what Stripe is told.
    Any other answer is a failure, and Stripe delivers the event again.
    """

    @property
    def path(self) -> str:
        """The path of the webhook."""
        return STRIPE_WEBHOOK_ROUTE

    async def receive(self, delivery: WebhookDelivery) -> WebhookResult:
        """Hand the delivery to the WebAPI."""
        try:
            payload = delivery.payload.decode("utf-8")
        except UnicodeDecodeError:
            return WebhookResult.REFUSED

        response = await receive_stripe_webhook(
            client=self._ports.webapi_client.client,
            body=ReceiveStripeWebhookArgs(
                payload=payload, signature=delivery.headers.get(_SIGNATURE_HEADER)
            ),
        )
        if response.status_code.is_success:
            return WebhookResult.ACCEPTED
        if response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY:
            return WebhookResult.REFUSED
        raise StripeWebhookFailedError(
            f"The WebAPI answered {response.status_code.value} to a Stripe delivery"
        )
