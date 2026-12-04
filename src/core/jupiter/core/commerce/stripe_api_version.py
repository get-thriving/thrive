"""The version of Stripe's API that commerce talks, in one place."""

from typing import Final

# The one version of Stripe's API that everything here is written against: the
# client sends it with every request, and the webhook endpoint in
# infra/stripe/main.tf asks for the same, so that what Stripe pushes and what
# commerce fetches have the same shape. It is the one the pinned SDK was
# generated for. On it, the end of the current period lives on the subscription
# item and not on the subscription. Moving it is a decision: change it here and
# in Terraform, together with the SDK.
STRIPE_API_VERSION: Final[str] = "2026-11-18.endive"
