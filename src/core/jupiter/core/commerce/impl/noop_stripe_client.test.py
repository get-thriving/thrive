"""Tests for the Stripe client of a deployment that sells nothing."""

import asyncio

import pytest
from jupiter.core.commerce.impl.noop_stripe_client import NoopStripeClient
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.stripe_event.stripe_charge_id import StripeChargeId
from jupiter.core.commerce.testing.stripe_events import CUSTOMER_ID, SUBSCRIPTION_ID
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.licensing.licensee_name import LicenseeName


def test_the_noop_client_does_not_sell() -> None:
    client = NoopStripeClient()

    with pytest.raises(StripeClient.NotConfiguredError):
        client.construct_event(b"{}", None)
    with pytest.raises(StripeClient.NotConfiguredError):
        asyncio.run(client.retrieve_subscription(SUBSCRIPTION_ID))
    with pytest.raises(StripeClient.NotConfiguredError):
        asyncio.run(client.retrieve_customer(CUSTOMER_ID))
    with pytest.raises(StripeClient.NotConfiguredError):
        asyncio.run(client.list_open_subscription_ids())
    with pytest.raises(StripeClient.NotConfiguredError):
        asyncio.run(client.list_paid_invoices(SUBSCRIPTION_ID))
    with pytest.raises(StripeClient.NotConfiguredError):
        asyncio.run(client.find_fully_refunded_invoice(StripeChargeId("ch_1")))
    with pytest.raises(StripeClient.NotConfiguredError):
        asyncio.run(client.cancel_subscription(SUBSCRIPTION_ID))
    with pytest.raises(StripeClient.NotConfiguredError):
        asyncio.run(
            client.create_self_hosted_checkout_session(
                LicenseeName("The Smiths"),
                SystemUrl("https://app.example.com/paid"),
                SystemUrl("https://app.example.com/store"),
            )
        )
    with pytest.raises(StripeClient.NotConfiguredError):
        asyncio.run(
            client.retrieve_checkout_session(StripeCheckoutSessionId("cs_test_1"))
        )
    assert client.portal_login_url is None
