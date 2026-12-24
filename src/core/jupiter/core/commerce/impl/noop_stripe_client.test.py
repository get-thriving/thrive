"""Tests for the Stripe client of a deployment that sells nothing."""

import asyncio
from collections.abc import Coroutine
from typing import Any

import pytest
from jupiter.core.commerce.impl.noop_stripe_client import NoopStripeClient
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.stripe_event.stripe_charge_id import StripeChargeId
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.testing.stripe_events import CUSTOMER_ID, SUBSCRIPTION_ID
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.entity_id import EntityId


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


def test_nothing_that_buys_or_stamps_goes_through_either() -> None:
    client = NoopStripeClient()
    url = SystemUrl("https://app.example.com/back")
    calls: list[Coroutine[Any, Any, object]] = [
        client.retrieve_invoice_page_url(StripeInvoiceId("in_1")),
        client.create_customer(EmailAddress("ada@example.com"), "Ada", EntityId("1")),
        client.expire_open_checkout_sessions(CUSTOMER_ID),
        client.create_checkout_session(
            CUSTOMER_ID,
            PriceLookupKey.HOSTED_MONTHLY,
            EntityId("1"),
            None,
            url,
            url,
            None,
        ),
        client.create_portal_session(CUSTOMER_ID, url),
        client.stamp_customer(CUSTOMER_ID),
        client.stamp_subscription(SUBSCRIPTION_ID),
        client.stamp_invoice(StripeInvoiceId("in_1")),
    ]

    for call in calls:
        with pytest.raises(StripeClient.NotConfiguredError):
            asyncio.run(call)
    with pytest.raises(StripeClient.NotConfiguredError):
        assert client.origin
