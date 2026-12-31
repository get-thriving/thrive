"""Stripe test-mode events, and signing them the way Stripe does, for the tests.

The events in ``events/`` are shaped like the ones Stripe's test mode pushes to
the webhook (see its README). They are signed with a made-up secret, the way
Stripe signs with the endpoint's.
"""

import hashlib
import hmac
import json
import time
from pathlib import Path

from jupiter.core.commerce.impl.stripe_stripe_client import StripeStripeClient
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.universe import Universe

# Where this deployment is, and another one that shares its Stripe account.
ORIGIN = StripeOrigin(
    instance=Instance("main"), env=Env.LOCAL, universe=Universe("dev")
)
OTHER_ORIGIN = StripeOrigin(
    instance=Instance("elsewhere"), env=Env.LOCAL, universe=Universe("dev")
)
EVENTS = Path(__file__).parent / "events"
WEBHOOK_SECRET = "whsec_a_secret_for_the_tests"  # nosec B105
SUBSCRIPTION_ID = StripeSubscriptionId("sub_1TestHostedMonthly")
CUSTOMER_ID = StripeCustomerId("cus_TestHosted")


def event_body(name: str) -> bytes:
    """The body of the event in ``events/<name>.json``."""
    return (EVENTS / f"{name}.json").read_bytes()


def sign(payload: bytes, *, secret: str = WEBHOOK_SECRET, at: int | None = None) -> str:
    """The `Stripe-Signature` header for a body."""
    signed_at = int(time.time()) if at is None else at
    digest = hmac.new(
        secret.encode(), f"{signed_at}.".encode() + payload, hashlib.sha256
    ).hexdigest()
    return f"t={signed_at},v1={digest}"


def real_client(managed_payments: bool = False) -> StripeStripeClient:
    """The client that ships, with a key that reaches nothing, here at ``ORIGIN``."""
    return StripeStripeClient(
        api_key="sk_test_unused",
        webhook_secret=WEBHOOK_SECRET,
        origin=ORIGIN,
        managed_payments=managed_payments,
        portal_login_url=None,
    )


def signed_event_of_type(event_type: str) -> bytes:
    """The body of an event of ``event_type``, about a customer."""
    return json.dumps(
        {
            "id": "evt_1TestOther",
            "object": "event",
            "api_version": StripeClient.API_VERSION,
            "created": 1_800_000_000,
            "livemode": False,
            "type": event_type,
            "data": {"object": {"id": "cus_TestHosted", "object": "customer"}},
        }
    ).encode()
