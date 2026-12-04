"""The route Stripe pushes its events to."""

from typing import Final

# Served by the webhooks service. The URL of the webhook endpoint in Stripe is
# this on the webhooks service's host, and comes from `STRIPE_PROD_WEBHOOK_URL` in
# `infra/Config.infra`. A test keeps the two together.
STRIPE_WEBHOOK_ROUTE: Final[str] = "/commerce/stripe-webhook"
