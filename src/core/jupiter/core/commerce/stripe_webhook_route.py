"""The route Stripe pushes its events to."""

from typing import Final

# Served by the WebAPI when `COMMERCE=stripe`. The URL of the webhook endpoint in
# Stripe is this on the WebAPI's host, and comes from `STRIPE_WEBHOOK_URL` in
# `infra/Config.infra`. A test keeps the two together.
STRIPE_WEBHOOK_ROUTE: Final[str] = "/commerce/stripe-webhook"
