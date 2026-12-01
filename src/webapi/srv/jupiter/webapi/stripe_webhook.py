"""The route Stripe pushes its events to (ADR 0024)."""

from typing import Final

from fastapi import Request, Response, status
from jupiter.core.commerce.service.receive_stripe_webhook import (
    ReceiveStripeWebhookService,
)
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.use_case.handle_stripe_event import (
    HandleStripeEventArgs,
    HandleStripeEventUseCase,
)
from jupiter.framework.use_case import EmptySession
from jupiter.webapi.config import JupiterWebApiAppForm

STRIPE_WEBHOOK_ROUTE: Final[str] = "/commerce/stripe-webhook"


def add_stripe_webhook_route(
    app_form: JupiterWebApiAppForm, stripe_client: StripeClient
) -> None:
    """Add the Stripe webhook to the WebAPI. Only done when `COMMERCE=stripe`.

    It is a raw route because the signature is over the body exactly as Stripe
    sent it. It answers 400 to a delivery that isn't Stripe's, and 200 when the
    event was handled, or had been before. Any other failure is a 500, which
    makes Stripe deliver the event again.
    """

    async def handle_event(args: HandleStripeEventArgs) -> None:
        use_case = app_form.build_background_use_case(HandleStripeEventUseCase)
        await use_case.execute(EmptySession(), args)

    receive = ReceiveStripeWebhookService(stripe_client, handle_event)

    async def stripe_webhook(request: Request) -> Response:
        payload = await request.body()
        accepted = await receive.do_it(payload, request.headers.get("stripe-signature"))
        return Response(
            status_code=(
                status.HTTP_200_OK if accepted else status.HTTP_400_BAD_REQUEST
            )
        )

    app_form.add_raw_route(STRIPE_WEBHOOK_ROUTE, stripe_webhook, methods=["POST"])
