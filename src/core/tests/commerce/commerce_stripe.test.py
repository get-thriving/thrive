"""Tests for the Stripe foundation of commerce: the webhook and the mirror.

The webhook tests use test-mode events (src/core/tests/commerce/events), signed
with a made-up secret the way Stripe signs with the endpoint's. The mirror tests
run against real repositories over an in-memory SQLite database, with a fake
Stripe to answer what the mirror asks.
"""

import asyncio
import dataclasses
import hashlib
import hmac
import json
import re
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import jupiter.core
import pytest
import stripe
from jupiter.core.commerce.domain import (
    THE_COMMERCE_DOMAIN_REF_ID,
    CommerceDomain,
    CommerceDomainRepository,
)
from jupiter.core.commerce.impl.noop_stripe_client import NoopStripeClient
from jupiter.core.commerce.impl.sqlite_repository import (
    SqliteCommerceDomainRepository,
    SqliteCustomerRepository,
    SqliteIssuedLicenseRepository,
    SqliteStripeEventRepository,
    SqliteSubscriptionRepository,
)
from jupiter.core.commerce.impl.stripe_stripe_client import StripeStripeClient
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.root import Customer, CustomerRepository
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.customer.stripe_checkout_session_snapshot import (
    StripeCheckoutSessionSnapshot,
)
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.customer.stripe_customer_snapshot import (
    StripeCustomerSnapshot,
)
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.issued_license.stripe_invoice_snapshot import (
    StripeInvoiceSnapshot,
)
from jupiter.core.commerce.sub.stripe_event.root import (
    StripeEvent,
    StripeEventRepository,
)
from jupiter.core.commerce.sub.stripe_event.stripe_charge_id import StripeChargeId
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.commerce.sub.stripe_event.stripe_signature_header import (
    StripeSignatureHeader,
)
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_event import (
    StripeWebhookEvent,
)
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_outcome import (
    StripeWebhookOutcome,
)
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_payload import (
    StripeWebhookPayload,
)
from jupiter.core.commerce.sub.stripe_event.use_case.receive import (
    ReceiveStripeWebhookArgs,
    ReceiveStripeWebhookUseCase,
)
from jupiter.core.commerce.sub.subscription.billing_interval import BillingInterval
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import (
    Subscription,
    SubscriptionRepository,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.config import JupiterGuestMutationContext
from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.impl.sqlite_repository import (
    SqliteLicenseDomainRepository,
    SqliteLicenseRepository,
)
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.universe import Universe
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.realm.realm import EventStoreRealm
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from pydantic_core import to_jsonable_python
from sqlalchemy import MetaData, insert
from sqlalchemy.ext.asyncio import create_async_engine

NOW = Timestamp.from_unix_timestamp(1_800_000_000)
EVENTS = Path(__file__).parent / "events"
WEBHOOK_SECRET = "whsec_a_secret_for_the_tests"  # nosec B105
PERIOD_END = Timestamp.from_unix_timestamp(1_802_592_000)

# Where this deployment is, and another one that shares its Stripe account.
ORIGIN = StripeOrigin(
    instance=Instance("main"), env=Env.LOCAL, universe=Universe("dev")
)
OTHER_ORIGIN = StripeOrigin(
    instance=Instance("elsewhere"), env=Env.LOCAL, universe=Universe("dev")
)

SUBSCRIPTION_ID = StripeSubscriptionId("sub_1TestHostedMonthly")
CUSTOMER_ID = StripeCustomerId("cus_TestHosted")

# What this deployment signs licenses with, made up for the tests.
SIGNING_KEY = LicenseSigningKey(
    kid=LicenseKid("dev-1"), private_key=LicensePrivateKey.generate()
)


def context_at(at: Timestamp) -> DomainContext:
    return DomainContext(
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        event_source="test",
        action_timestamp=at,
        _context_str="test",
    )


# Signing, as Stripe does it


def event_body(name: str) -> bytes:
    return (EVENTS / f"{name}.json").read_bytes()


def sign(payload: bytes, *, secret: str = WEBHOOK_SECRET, at: int | None = None) -> str:
    """The `Stripe-Signature` header for a body."""
    signed_at = int(time.time()) if at is None else at
    digest = hmac.new(
        secret.encode(), f"{signed_at}.".encode() + payload, hashlib.sha256
    ).hexdigest()
    return f"t={signed_at},v1={digest}"


def real_client(managed_payments: bool = False) -> StripeStripeClient:
    return StripeStripeClient(
        api_key="sk_test_unused",
        webhook_secret=WEBHOOK_SECRET,
        origin=ORIGIN,
        managed_payments=managed_payments,
        portal_login_url=None,
    )


# Reading the events


@pytest.mark.parametrize(
    ("name", "event_type", "subscription_id", "invoice_id"),
    [
        (
            "customer_subscription_updated",
            "customer.subscription.updated",
            "sub_1TestHostedMonthly",
            None,
        ),
        (
            "customer_subscription_deleted",
            "customer.subscription.deleted",
            "sub_1TestHostedMonthly",
            None,
        ),
        ("invoice_paid", "invoice.paid", "sub_1TestHostedMonthly", "in_1TestInvoice"),
        (
            "checkout_session_completed",
            "checkout.session.completed",
            "sub_1TestHostedMonthly",
            None,
        ),
        # A charge doesn't name its invoice on this API version.
        ("charge_refunded", "charge.refunded", None, None),
    ],
)
def test_a_signed_event_is_read(
    name: str, event_type: str, subscription_id: str | None, invoice_id: str | None
) -> None:
    payload = event_body(name)

    event = real_client().construct_event(payload, sign(payload))

    assert event is not None
    assert event.event_type == StripeEventType(event_type)
    assert event.subscription_id == (
        None if subscription_id is None else StripeSubscriptionId(subscription_id)
    )
    assert event.invoice_id == (
        None if invoice_id is None else StripeInvoiceId(invoice_id)
    )
    assert str(event.event_id).startswith("evt_1Test")


def test_an_event_signed_with_another_secret_is_refused() -> None:
    payload = event_body("invoice_paid")

    other_secret = "whsec_not_ours"  # nosec B105
    header = sign(payload, secret=other_secret)

    with pytest.raises(StripeClient.InvalidSignatureError):
        real_client().construct_event(payload, header)


def test_a_body_changed_after_signing_is_refused() -> None:
    payload = event_body("invoice_paid")
    header = sign(payload)

    with pytest.raises(StripeClient.InvalidSignatureError):
        real_client().construct_event(payload.replace(b"500", b"1"), header)


def test_an_old_delivery_is_refused() -> None:
    payload = event_body("invoice_paid")
    an_hour_ago = int(time.time()) - 3600

    with pytest.raises(StripeClient.InvalidSignatureError):
        real_client().construct_event(payload, sign(payload, at=an_hour_ago))


def test_a_delivery_with_no_signature_is_refused() -> None:
    with pytest.raises(StripeClient.InvalidSignatureError):
        real_client().construct_event(event_body("invoice_paid"), None)


def test_a_signed_body_that_is_not_json_is_refused() -> None:
    payload = b"definitely not json"

    with pytest.raises(StripeClient.InvalidSignatureError):
        real_client().construct_event(payload, sign(payload))


def signed_event_of_type(event_type: str) -> bytes:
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


def test_an_event_of_a_type_commerce_does_not_act_on_is_not_read() -> None:
    payload = signed_event_of_type("customer.created")

    assert real_client().construct_event(payload, sign(payload)) is None


def client_answering(
    *,
    subscription: dict[str, Any] | None = None,
    customer: dict[str, Any] | None = None,
) -> StripeStripeClient:
    """A client whose Stripe answers with these objects, as the SDK builds them."""

    async def retrieve_subscription(_id: str) -> Any:
        return stripe.Subscription.construct_from(
            cast(dict[str, Any], subscription), "sk_test_unused"
        )

    async def retrieve_customer(_id: str) -> Any:
        return stripe.Customer.construct_from(
            cast(dict[str, Any], customer), "sk_test_unused"
        )

    client = real_client()
    client._client = cast(  # type: ignore[misc]
        Any,
        SimpleNamespace(
            v1=SimpleNamespace(
                subscriptions=SimpleNamespace(retrieve_async=retrieve_subscription),
                customers=SimpleNamespace(retrieve_async=retrieve_customer),
            )
        ),
    )
    return client


def read_subscription(raw: dict[str, Any]) -> StripeSubscriptionSnapshot:
    return asyncio.run(
        client_answering(subscription=raw).retrieve_subscription(SUBSCRIPTION_ID)
    )


def read_customer(raw: dict[str, Any]) -> StripeCustomerSnapshot:
    return asyncio.run(client_answering(customer=raw).retrieve_customer(CUSTOMER_ID))


def subscription_object() -> dict[str, Any]:
    event = json.loads(event_body("customer_subscription_updated"))
    return cast(dict[str, Any], event["data"]["object"])


def test_a_subscription_is_read_into_values() -> None:
    snapshot = read_subscription(subscription_object())

    assert snapshot == StripeSubscriptionSnapshot(
        subscription_id=SUBSCRIPTION_ID,
        customer_id=CUSTOMER_ID,
        status=SubscriptionStatus.ACTIVE,
        price_lookup_key=PriceLookupKey.HOSTED_MONTHLY,
        current_period_end=PERIOD_END,
        cancel_at_period_end=False,
        licensee_name=None,
        origin=None,
    )


def test_a_subscription_with_a_date_to_end_on_is_one_that_ends() -> None:
    """What the customer portal does when the customer cancels."""
    raw = subscription_object()
    raw["cancel_at_period_end"] = False
    raw["cancel_at"] = 1_800_000_000

    assert read_subscription(raw).cancel_at_period_end


def test_a_subscription_set_to_cancel_at_its_period_end_is_one_that_ends() -> None:
    raw = subscription_object()
    raw["cancel_at_period_end"] = True
    raw["cancel_at"] = None

    assert read_subscription(raw).cancel_at_period_end


def test_a_price_that_is_not_in_the_catalog_reads_as_none() -> None:
    raw = subscription_object()
    raw["items"]["data"][0]["price"]["lookup_key"] = "made_by_hand"

    assert read_subscription(raw).price_lookup_key is None

    raw["items"]["data"][0]["price"]["lookup_key"] = None

    assert read_subscription(raw).price_lookup_key is None


def test_the_licensee_name_is_read_from_the_metadata_of_the_subscription() -> None:
    raw = subscription_object()
    raw["metadata"] = {"licensee_name": "  The Smiths "}

    assert read_subscription(raw).licensee_name == LicenseeName("The Smiths")

    raw["metadata"] = {"licensee_name": "   "}

    assert read_subscription(raw).licensee_name is None


def test_a_subscription_with_two_items_is_refused() -> None:
    raw = subscription_object()
    raw["items"]["data"].append(raw["items"]["data"][0])

    with pytest.raises(ValueError, match="expected one"):
        read_subscription(raw)


def test_a_customer_is_read_into_values() -> None:
    snapshot = read_customer(
        {"id": "cus_TestHosted", "email": "ada@example.com", "name": "Ada Lovelace"}
    )

    assert snapshot == StripeCustomerSnapshot(
        customer_id=CUSTOMER_ID,
        email=EmailAddress("ada@example.com"),
        name="Ada Lovelace",
        origin=None,
    )


# What the client stamps on what it makes, and reads back.
TAGS = {
    "thrive_instance": "main",
    "thrive_env": "local",
    "thrive_universe": "dev",
}


def test_what_the_client_makes_is_stamped_with_where_it_is() -> None:
    created: list[dict[str, Any]] = []

    async def create(params: dict[str, Any]) -> Any:
        created.append(params)
        return stripe.Customer.construct_from({"id": "cus_New"}, "sk")

    client = client_with(customers=SimpleNamespace(create_async=create))

    asyncio.run(
        client.create_customer(EmailAddress("ada@example.com"), "Ada", EntityId("3"))
    )

    assert created == [
        {
            "email": "ada@example.com",
            "name": "Ada",
            "metadata": {"user_ref_id": "3", **TAGS},
        }
    ]


def test_a_customer_is_made_on_a_test_clock_when_one_is_asked_for() -> None:
    created: list[dict[str, Any]] = []

    async def create(params: dict[str, Any]) -> Any:
        created.append(params)
        return stripe.Customer.construct_from({"id": "cus_New"}, "sk")

    client = client_with(customers=SimpleNamespace(create_async=create))

    asyncio.run(
        client.create_customer(
            EmailAddress("ada@example.com"), "Ada", EntityId("3"), "clock_1"
        )
    )

    assert created[0]["test_clock"] == "clock_1"


def test_the_stamp_of_a_subscription_and_a_customer_is_read_back() -> None:
    raw = subscription_object()
    raw["metadata"] = dict(TAGS)

    assert read_subscription(raw).origin == ORIGIN
    assert (
        read_customer({"id": "cus_1", "email": None, "metadata": dict(TAGS)}).origin
        == ORIGIN
    )


@pytest.mark.parametrize(
    "metadata",
    [
        {},
        {"licensee_name": "Ada"},
        # Some of it is no stamp of ours.
        {"thrive_instance": "main"},
        {"thrive_instance": "main", "thrive_env": "local"},
        {**TAGS, "thrive_env": "not-an-env"},
        {**TAGS, "thrive_universe": "Not A Universe"},
        {**TAGS, "thrive_instance": "  "},
    ],
)
def test_what_has_no_complete_stamp_reads_as_unstamped(
    metadata: dict[str, str],
) -> None:
    raw = subscription_object()
    raw["metadata"] = metadata

    assert read_subscription(raw).origin is None
    assert (
        read_customer({"id": "cus_1", "email": None, "metadata": metadata}).origin
        is None
    )


def test_a_customer_with_no_metadata_at_all_is_unstamped() -> None:
    assert read_customer({"id": "cus_1", "email": None}).origin is None


def test_a_customer_with_no_email_we_can_read_has_none() -> None:
    assert read_customer({"id": "cus_1", "email": None}).email is None
    assert read_customer({"id": "cus_1", "email": "nope"}).email is None


def test_each_price_knows_which_way_it_sells() -> None:
    assert PriceLookupKey.HOSTED_MONTHLY.channel == LicenseChannel.HOSTED
    assert PriceLookupKey.HOSTED_YEARLY.channel == LicenseChannel.HOSTED
    assert PriceLookupKey.SELFHOSTED_YEARLY.channel == LicenseChannel.SELF_HOSTED


@pytest.mark.parametrize(
    ("key", "interval", "seats", "grace_days"),
    [
        (PriceLookupKey.HOSTED_MONTHLY, BillingInterval.MONTHLY, 1, 15),
        (PriceLookupKey.HOSTED_YEARLY, BillingInterval.YEARLY, 1, 15),
        (PriceLookupKey.SELFHOSTED_YEARLY, BillingInterval.YEARLY, 5, 30),
    ],
)
def test_each_price_knows_how_often_it_bills_and_what_its_license_covers(
    key: PriceLookupKey, interval: BillingInterval, seats: int, grace_days: int
) -> None:
    assert key.interval == interval
    assert key.seats == LicenseSeats(seats)
    assert key.grace_days.the_days == grace_days


INFRA = Path(__file__).parents[4] / "infra"


def _stripe_module() -> str:
    """What Thrive sells in one Stripe account, which every account gets."""
    return (INFRA / "stripe" / "main.tf").read_text()


def _terraform_resources(kind: str) -> dict[str, str]:
    """The body of every resource of this kind in the Stripe module, by name."""
    terraform = _stripe_module()
    return {
        match.group(1): match.group(2)
        for match in re.finditer(
            rf'resource "{kind}" "(\w+)" \{{(.*?)\n\}}\n', terraform, re.DOTALL
        )
    }


def test_the_hosted_product_has_the_tax_code_of_personal_use_saas() -> None:
    """Managed Payments needs an eligible tax code on what it sells."""
    products = _terraform_resources("stripe_product")

    assert 'tax_code    = "txcd_10103000"' in products["thrive"]


def test_the_self_hosted_product_has_the_tax_code_of_personal_use_downloads() -> None:
    """Without one Managed Payments refuses to start a checkout for the license."""
    products = _terraform_resources("stripe_product")

    assert 'tax_code    = "txcd_10202000"' in products["thrive_self_hosted"]


def test_every_price_says_whether_tax_is_on_top_of_it() -> None:
    """Managed Payments adds tax by default: the price says so explicitly."""
    prices = _terraform_resources("stripe_price")

    assert len(prices) == len(PriceLookupKey)
    for name, body in prices.items():
        assert 'tax_behavior = "exclusive"' in body, name


def test_terraform_bills_each_price_as_often_as_the_code_says() -> None:
    terraform = _stripe_module()
    intervals = {BillingInterval.MONTHLY: "month", BillingInterval.YEARLY: "year"}

    for key in PriceLookupKey:
        found = re.search(
            rf'lookup_key\s*=\s*"{key.value}".*?recurring\s*\{{\s*interval\s*=\s*"(\w+)"',
            terraform,
            re.DOTALL,
        )

        assert found is not None, key
        assert found.group(1) == intervals[key.interval], key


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


def test_the_webhook_endpoint_asks_for_the_events_commerce_handles() -> None:
    terraform = _stripe_module()
    asked_for = {
        raw for raw in (str(t) for t in StripeEventType) if f'"{raw}"' in terraform
    }

    assert asked_for == {str(t) for t in StripeEventType}


def test_the_webhook_url_of_the_infra_config_ends_in_the_route() -> None:
    config = (Path(__file__).parents[4] / "infra" / "Config.infra").read_text()
    url = next(
        line.split("=", 1)[1]
        for line in config.splitlines()
        if line.startswith("STRIPE_PROD_WEBHOOK_URL=")
    )

    assert url.startswith("https://")
    assert url.endswith(StripeClient.WEBHOOK_ROUTE)


def test_stripe_listen_forwards_to_the_route() -> None:
    """What local instances forward to is the route the webhooks service serves."""
    template = (
        Path(__file__).parents[4] / "tasks" / "_resources" / "pm2.config.dev.js.hbs"
    ).read_text()

    assert (
        f'args: "listen --all-snapshot --forward-to {{{{webhooksServerUrl}}}}{StripeClient.WEBHOOK_ROUTE}"'
        in template
    )


def test_terraform_and_the_client_talk_the_same_api_version() -> None:
    assert f'stripe_api_version = "{StripeClient.API_VERSION}"' in _stripe_module()


@pytest.mark.parametrize("account", ["prod", "dev", "ci"])
def test_every_stripe_account_gets_what_thrive_sells(account: str) -> None:
    """One module, called for each Stripe account that is wired in."""
    terraform = (INFRA / "terraform.tf").read_text()

    assert f'module "stripe_{account}" {{\n  source = "./stripe"' in terraform


def test_the_picture_of_the_products_is_a_file_of_the_landing_page() -> None:
    """Stripe fetches it from the landing page's host, so the file has to be there."""
    terraform = (INFRA / "terraform.tf").read_text()
    found = re.search(
        r'stripe_product_images\s*=\s*\["\$\{var\.HOSTED_GLOBAL_LANDING_URL\}/([^"]+)"\]',
        terraform,
    )

    assert found is not None
    landing_public = Path(__file__).parents[4] / "src" / "landing" / "public"
    assert (landing_public / found.group(1)).is_file()


@pytest.mark.parametrize("task", ["plan", "apply", "import"])
def test_the_infra_tasks_hand_terraform_the_landing_url(task: str) -> None:
    root = Path(__file__).parents[4]
    config = (root / "src" / "Config.global").read_text()
    script = (root / "tasks" / "infra" / f"{task}.sh").read_text()

    assert re.search(
        r"^HOSTED_GLOBAL_LANDING_URL=https://\S+[^/]$", config, re.MULTILINE
    )
    assert (
        'export TF_VAR_HOSTED_GLOBAL_LANDING_URL="$HOSTED_GLOBAL_LANDING_URL"' in script
    )


def test_every_stripe_account_shows_the_picture_of_the_products() -> None:
    terraform = (INFRA / "terraform.tf").read_text()

    assert terraform.count("product_images = local.stripe_product_images") == 3


def test_the_use_case_args_are_recorded_without_the_body() -> None:
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)
    payload = event_body("invoice_paid")
    args = ReceiveStripeWebhookArgs(
        payload=StripeWebhookPayload(payload.decode()),
        signature=StripeSignatureHeader(sign(payload)),
    )

    encoded = registry.db_encode(args, EventStoreRealm)

    # What customers gave Stripe, and the signature, stay out of the event store.
    assert json.loads(json.dumps(to_jsonable_python(encoded))) == {
        "payload": "******",
        "signature": "******",
    }


# Asking Stripe for more


def client_with(managed_payments: bool = False, **v1: Any) -> StripeStripeClient:
    """A client whose SDK is made of what the test hands it."""
    client = real_client(managed_payments)
    client._client = cast(  # type: ignore[misc]
        Any, SimpleNamespace(v1=SimpleNamespace(**v1))
    )
    return client


def a_page(*objects: Any, has_more: bool = False) -> Any:
    return SimpleNamespace(data=list(objects), has_more=has_more)


def an_invoice(
    *lines: dict[str, Any],
    invoice_id: str = "in_1Test",
    metadata: dict[str, str] | None = None,
) -> Any:
    return stripe.Invoice.construct_from(
        {
            "id": invoice_id,
            "object": "invoice",
            "lines": {"data": list(lines)},
            "metadata": metadata or {},
        },
        "sk_test_unused",
    )


def a_line(
    start: int, end: int, *, proration: bool = False, amount: int = 500
) -> dict[str, Any]:
    return {
        "amount": amount,
        "period": {"start": start, "end": end},
        "parent": {
            "type": "subscription_item_details",
            "subscription_item_details": {"proration": proration},
        },
    }


def list_paid_invoices(*invoices: Any) -> list[StripeInvoiceSnapshot]:
    async def list_async(params: dict[str, Any]) -> Any:
        assert params["subscription"] == str(SUBSCRIPTION_ID)
        assert params["status"] == "paid"
        return a_page(*invoices)

    return asyncio.run(
        client_with(invoices=SimpleNamespace(list_async=list_async)).list_paid_invoices(
            SUBSCRIPTION_ID
        )
    )


def test_a_paid_invoice_is_read_as_the_period_it_bought() -> None:
    snapshots = list_paid_invoices(an_invoice(a_line(1_800_000_000, 1_802_592_000)))

    assert snapshots == [
        StripeInvoiceSnapshot(
            invoice_id=StripeInvoiceId("in_1Test"),
            subscription_id=SUBSCRIPTION_ID,
            period_start=NOW,
            period_end=PERIOD_END,
            origin=None,
        )
    ]


def test_the_stamp_of_an_invoice_is_read_back() -> None:
    snapshots = list_paid_invoices(
        an_invoice(
            a_line(1_800_000_000, 1_802_592_000),
            metadata={
                "thrive_instance": "main",
                "thrive_env": "local",
                "thrive_universe": "dev",
            },
        )
    )

    assert snapshots[0].origin == ORIGIN


def test_the_credit_of_a_plan_change_is_not_time_that_was_bought() -> None:
    snapshots = list_paid_invoices(
        an_invoice(
            # Credit for what was left of the old plan.
            a_line(1_800_000_000, 1_801_000_000, proration=True, amount=-500),
            # The new plan, for its whole period.
            a_line(1_800_000_000, 1_831_536_000),
        )
    )

    assert len(snapshots) == 1
    assert snapshots[0].period_start == NOW
    assert snapshots[0].period_end == Timestamp.from_unix_timestamp(1_831_536_000)


def test_a_plan_change_that_only_has_prorations_bought_what_its_charge_covers() -> None:
    """From monthly to yearly: a credit, and a charge for the new period."""
    snapshots = list_paid_invoices(
        an_invoice(
            a_line(1_800_000_000, 1_801_000_000, proration=True, amount=-500),
            a_line(1_800_000_000, 1_831_536_000, proration=True, amount=5_000),
        )
    )

    assert len(snapshots) == 1
    assert snapshots[0].period_start == NOW
    assert snapshots[0].period_end == Timestamp.from_unix_timestamp(1_831_536_000)


def test_an_invoice_with_nothing_bought_on_it_is_left_out() -> None:
    assert (
        list_paid_invoices(
            an_invoice(
                a_line(1_800_000_000, 1_801_000_000, proration=True, amount=-500)
            ),
            an_invoice({"period": {"start": 1, "end": 2}, "parent": None}),
            an_invoice(),
        )
        == []
    )


@pytest.mark.parametrize(
    "page",
    ["https://invoice.stripe.com/i/acct_1Test/test_YWNj0200?s=ap", None],
)
def test_an_invoices_page_is_the_one_stripe_hosts(page: str | None) -> None:
    async def retrieve_async(invoice_id: str) -> Any:
        assert invoice_id == "in_1Test"
        return stripe.Invoice.construct_from(
            {"id": invoice_id, "hosted_invoice_url": page}, "sk_test_unused"
        )

    client = client_with(invoices=SimpleNamespace(retrieve_async=retrieve_async))

    found = asyncio.run(client.retrieve_invoice_page_url(StripeInvoiceId("in_1Test")))

    assert found == (None if page is None else URL(page))


def test_a_fully_refunded_charge_is_traced_to_its_invoice() -> None:
    async def retrieve_async(charge_id: str) -> Any:
        return stripe.Charge.construct_from(
            {"id": charge_id, "refunded": True, "payment_intent": "pi_1Test"},
            "sk_test_unused",
        )

    async def list_async(params: dict[str, Any]) -> Any:
        assert params["payment"] == {
            "type": "payment_intent",
            "payment_intent": "pi_1Test",
        }
        return a_page(
            stripe.InvoicePayment.construct_from(
                {"id": "inpay_1", "invoice": "in_1Test"}, "sk_test_unused"
            )
        )

    client = client_with(
        charges=SimpleNamespace(retrieve_async=retrieve_async),
        invoice_payments=SimpleNamespace(list_async=list_async),
    )

    found = asyncio.run(client.find_fully_refunded_invoice(StripeChargeId("ch_1")))

    assert found == StripeInvoiceId("in_1Test")


def test_a_charge_refunded_in_part_is_not_traced() -> None:
    async def retrieve_async(charge_id: str) -> Any:
        return stripe.Charge.construct_from(
            {"id": charge_id, "refunded": False, "payment_intent": "pi_1Test"},
            "sk_test_unused",
        )

    client = client_with(charges=SimpleNamespace(retrieve_async=retrieve_async))

    assert (
        asyncio.run(client.find_fully_refunded_invoice(StripeChargeId("ch_1"))) is None
    )


def test_a_charge_that_paid_no_invoice_of_ours_is_not_traced() -> None:
    async def retrieve_async(charge_id: str) -> Any:
        return stripe.Charge.construct_from(
            {"id": charge_id, "refunded": True, "payment_intent": "pi_1Test"},
            "sk_test_unused",
        )

    async def list_async(params: dict[str, Any]) -> Any:
        return a_page()

    client = client_with(
        charges=SimpleNamespace(retrieve_async=retrieve_async),
        invoice_payments=SimpleNamespace(list_async=list_async),
    )

    assert (
        asyncio.run(client.find_fully_refunded_invoice(StripeChargeId("ch_1"))) is None
    )


def test_a_refunded_charge_event_names_the_charge() -> None:
    payload = event_body("charge_refunded")

    event = real_client().construct_event(payload, sign(payload))

    assert event is not None
    assert event.charge_id == StripeChargeId("ch_3TestCharge")
    assert event.invoice_id is None
    assert event.subscription_id is None


def test_checkout_is_started_for_the_price_with_who_it_is_for_in_the_metadata() -> None:
    created: list[dict[str, Any]] = []

    async def list_prices(params: dict[str, Any]) -> Any:
        assert params["lookup_keys"] == ["hosted_yearly"]
        return a_page(stripe.Price.construct_from({"id": "price_1Yearly"}, "sk"))

    async def create_session(params: dict[str, Any], options: dict[str, Any]) -> Any:
        created.append(params)
        return stripe.checkout.Session.construct_from(
            {"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}, "sk"
        )

    client = client_with(
        prices=SimpleNamespace(list_async=list_prices),
        checkout=SimpleNamespace(sessions=SimpleNamespace(create_async=create_session)),
    )

    url = asyncio.run(
        client.create_checkout_session(
            CUSTOMER_ID,
            PriceLookupKey.HOSTED_YEARLY,
            EntityId("7"),
            LicenseeName("Ada"),
            SystemUrl("https://app.example.com/paid"),
            SystemUrl("https://app.example.com/account"),
            None,
        )
    )

    assert str(url) == "https://checkout.stripe.com/c/pay/cs_1"
    assert created == [
        {
            "mode": "subscription",
            "customer": "cus_TestHosted",
            "line_items": [{"price": "price_1Yearly", "quantity": 1}],
            "success_url": "https://app.example.com/paid",
            "cancel_url": "https://app.example.com/account",
            "metadata": TAGS,
            "subscription_data": {
                "metadata": {
                    "customer_ref_id": "7",
                    "price_lookup_key": "hosted_yearly",
                    "licensee_name": "Ada",
                    **TAGS,
                }
            },
        }
    ]


def self_hosted_checkout(managed_payments: bool = False) -> dict[str, Any]:
    """The parameters of the Checkout the client starts for a self-hosted license."""
    created: list[dict[str, Any]] = []

    async def list_prices(params: dict[str, Any]) -> Any:
        assert params["lookup_keys"] == ["selfhosted_yearly"]
        return a_page(stripe.Price.construct_from({"id": "price_1SelfHosted"}, "sk"))

    async def create_session(params: dict[str, Any]) -> Any:
        created.append(params)
        return stripe.checkout.Session.construct_from(
            {"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}, "sk"
        )

    client = client_with(
        managed_payments,
        prices=SimpleNamespace(list_async=list_prices),
        checkout=SimpleNamespace(sessions=SimpleNamespace(create_async=create_session)),
    )
    url = asyncio.run(
        client.create_self_hosted_checkout_session(
            LicenseeName("The Smiths"),
            SystemUrl("https://app.example.com/app/public/store/self-hosted/success"),
            SystemUrl("https://app.example.com/app/public/store/self-hosted"),
        )
    )
    assert str(url) == "https://checkout.stripe.com/c/pay/cs_1"
    assert len(created) == 1
    return created[0]


def test_a_self_hosted_checkout_has_no_customer_and_says_who_the_license_is_for() -> (
    None
):
    params = self_hosted_checkout()

    assert params == {
        "mode": "subscription",
        "line_items": [{"price": "price_1SelfHosted", "quantity": 1}],
        "success_url": (
            "https://app.example.com/app/public/store/self-hosted/success"
            "?session_id={CHECKOUT_SESSION_ID}"
        ),
        "cancel_url": "https://app.example.com/app/public/store/self-hosted",
        "metadata": {"price_lookup_key": "selfhosted_yearly", **TAGS},
        "subscription_data": {
            "metadata": {
                "price_lookup_key": "selfhosted_yearly",
                "licensee_name": "The Smiths",
                **TAGS,
            }
        },
    }


def test_a_self_hosted_checkout_is_sent_back_with_the_session_id_after_a_query() -> (
    None
):
    created: list[dict[str, Any]] = []

    async def list_prices(params: dict[str, Any]) -> Any:
        return a_page(stripe.Price.construct_from({"id": "price_1SelfHosted"}, "sk"))

    async def create_session(params: dict[str, Any]) -> Any:
        created.append(params)
        return stripe.checkout.Session.construct_from(
            {"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}, "sk"
        )

    client = client_with(
        prices=SimpleNamespace(list_async=list_prices),
        checkout=SimpleNamespace(sessions=SimpleNamespace(create_async=create_session)),
    )
    asyncio.run(
        client.create_self_hosted_checkout_session(
            LicenseeName("The Smiths"),
            SystemUrl("https://app.example.com/success?from=store"),
            SystemUrl("https://app.example.com/store"),
        )
    )

    assert created[0]["success_url"] == (
        "https://app.example.com/success?from=store&session_id={CHECKOUT_SESSION_ID}"
    )


def test_a_self_hosted_checkout_asks_for_managed_payments_when_it_is_on() -> None:
    assert self_hosted_checkout(True)["managed_payments"] == {"enabled": True}
    assert "managed_payments" not in self_hosted_checkout(False)


def a_checkout_session(**changes: Any) -> Any:
    body: dict[str, Any] = {
        "id": "cs_test_1",
        "status": "complete",
        "payment_status": "paid",
        "subscription": "sub_1Test",
        "metadata": {"price_lookup_key": "selfhosted_yearly", **TAGS},
    }
    return stripe.checkout.Session.construct_from({**body, **changes}, "sk")


def read_checkout_session(session: Any) -> Any:
    async def retrieve(session_id: str) -> Any:
        assert session_id == "cs_test_1"
        if isinstance(session, Exception):
            raise session
        return session

    client = client_with(
        checkout=SimpleNamespace(sessions=SimpleNamespace(retrieve_async=retrieve)),
    )
    return asyncio.run(
        client.retrieve_checkout_session(StripeCheckoutSessionId("cs_test_1"))
    )


def test_a_paid_checkout_session_is_read_into_values() -> None:
    snapshot = read_checkout_session(a_checkout_session())

    assert snapshot.is_paid is True
    assert snapshot.subscription_id == StripeSubscriptionId("sub_1Test")
    assert snapshot.price_lookup_key == PriceLookupKey.SELFHOSTED_YEARLY
    assert snapshot.origin == ORIGIN


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "open"},
        {"status": "expired"},
        {"payment_status": "unpaid"},
    ],
    ids=["still open", "expired", "unpaid"],
)
def test_a_checkout_session_that_was_not_completed_and_paid_is_not_paid(
    changes: dict[str, Any],
) -> None:
    assert read_checkout_session(a_checkout_session(**changes)).is_paid is False


def test_a_checkout_session_with_nothing_to_pay_is_paid() -> None:
    session = a_checkout_session(payment_status="no_payment_required")

    assert read_checkout_session(session).is_paid is True


def test_a_checkout_session_that_carries_no_note_of_ours_reads_as_unstamped() -> None:
    snapshot = read_checkout_session(a_checkout_session(metadata={}, subscription=None))

    assert snapshot.price_lookup_key is None
    assert snapshot.origin is None
    assert snapshot.subscription_id is None


def test_a_checkout_session_stripe_does_not_have_is_none() -> None:
    error = stripe.InvalidRequestError(  # type: ignore[no-untyped-call]
        "No such checkout session", param="id", code="resource_missing"
    )

    assert read_checkout_session(error) is None


def test_any_other_failure_to_read_a_checkout_session_is_raised() -> None:
    error = stripe.InvalidRequestError(  # type: ignore[no-untyped-call]
        "Bad", param="id", code="parameter_invalid"
    )

    with pytest.raises(stripe.InvalidRequestError):
        read_checkout_session(error)


def test_the_client_says_where_the_portal_login_page_is() -> None:
    assert real_client().portal_login_url is None
    client = StripeStripeClient(
        api_key="sk_test_unused",
        webhook_secret=None,
        origin=ORIGIN,
        managed_payments=False,
        portal_login_url=URL("https://billing.stripe.com/p/login/test_abc"),
    )

    assert str(client.portal_login_url) == "https://billing.stripe.com/p/login/test_abc"


def _checkout_params(managed_payments: bool) -> dict[str, Any]:
    created: list[dict[str, Any]] = []

    async def list_prices(params: dict[str, Any]) -> Any:
        return a_page(stripe.Price.construct_from({"id": "price_1Yearly"}, "sk"))

    async def create_session(params: dict[str, Any], options: dict[str, Any]) -> Any:
        created.append(params)
        return stripe.checkout.Session.construct_from(
            {"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}, "sk"
        )

    client = client_with(
        managed_payments,
        prices=SimpleNamespace(list_async=list_prices),
        checkout=SimpleNamespace(sessions=SimpleNamespace(create_async=create_session)),
    )
    asyncio.run(
        client.create_checkout_session(
            CUSTOMER_ID,
            PriceLookupKey.HOSTED_YEARLY,
            EntityId("7"),
            None,
            SystemUrl("https://app.example.com/paid"),
            SystemUrl("https://app.example.com/account"),
            None,
        )
    )
    return created[0]


def test_checkout_asks_for_managed_payments_when_it_is_on() -> None:
    params = _checkout_params(True)

    assert params["managed_payments"] == {"enabled": True}
    # What Managed Payments takes away from a session is not asked for.
    for removed in (
        "automatic_tax",
        "tax_id_collection",
        "payment_method_types",
        "customer_update",
        "invoice_creation",
    ):
        assert removed not in params
    assert "invoice_settings" not in params["subscription_data"]


def test_checkout_does_not_mention_managed_payments_when_it_is_off() -> None:
    assert "managed_payments" not in _checkout_params(False)


def test_checkout_for_a_price_stripe_does_not_have_says_to_apply_terraform() -> None:
    async def list_prices(params: dict[str, Any]) -> Any:
        return a_page()

    client = client_with(prices=SimpleNamespace(list_async=list_prices))

    with pytest.raises(RuntimeError, match="Terraform"):
        asyncio.run(
            client.create_checkout_session(
                CUSTOMER_ID,
                PriceLookupKey.HOSTED_MONTHLY,
                EntityId("7"),
                None,
                SystemUrl("https://app.example.com/paid"),
                SystemUrl("https://app.example.com/account"),
                None,
            )
        )


def start_checkout(
    previous: str | None,
    price: PriceLookupKey = PriceLookupKey.HOSTED_MONTHLY,
    error: Exception | None = None,
) -> str:
    """Start a Checkout, and say which idempotency key Stripe was given."""
    keys: list[str] = []

    async def list_prices(params: dict[str, Any]) -> Any:
        return a_page(stripe.Price.construct_from({"id": "price_1"}, "sk"))

    async def create_session(params: dict[str, Any], options: dict[str, Any]) -> Any:
        keys.append(options["idempotency_key"])
        if error is not None:
            raise error
        return stripe.checkout.Session.construct_from(
            {"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}, "sk"
        )

    client = client_with(
        prices=SimpleNamespace(list_async=list_prices),
        checkout=SimpleNamespace(sessions=SimpleNamespace(create_async=create_session)),
    )
    asyncio.run(
        client.create_checkout_session(
            CUSTOMER_ID,
            price,
            EntityId("7"),
            None,
            SystemUrl("https://app.example.com/paid"),
            SystemUrl("https://app.example.com/account"),
            None if previous is None else StripeCheckoutSessionId(previous),
        )
    )
    return keys[0]


def test_requests_for_a_checkout_made_together_share_a_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(time, "time", lambda: 1_800_000_000.0)

    key = start_checkout("cs_test_Before")

    # Whatever they ask for, so that Stripe refuses to make a second one.
    assert start_checkout("cs_test_Before", PriceLookupKey.HOSTED_YEARLY) == key
    # Once there is a newer Checkout, or enough time has passed, it is another.
    assert start_checkout("cs_test_After") != key
    assert start_checkout(None) != key
    monkeypatch.setattr(time, "time", lambda: 1_800_000_600.0)
    assert start_checkout("cs_test_Before") != key


@pytest.mark.parametrize(
    "error",
    [
        stripe.IdempotencyError("other parameters", http_status=400),
        stripe.APIError("the key is in use", http_status=409),
    ],
)
def test_a_checkout_stripe_is_already_making_is_said_to_be(error: Exception) -> None:
    with pytest.raises(StripeClient.CheckoutInProgressError):
        start_checkout(None, error=error)


def test_a_failure_of_stripes_is_not_taken_for_a_checkout_in_progress() -> None:
    with pytest.raises(stripe.APIError):
        start_checkout(None, error=stripe.APIError("broken", http_status=500))


def expire_checkouts(
    sessions: list[tuple[str, str]], paid_meanwhile: set[str] | None = None
) -> tuple[StripeCheckoutSessionId | None, list[str]]:
    """End the open Checkouts of a customer who has these, as (id, status)."""
    expired: list[str] = []

    def session(session_id: str, status: str) -> Any:
        return stripe.checkout.Session.construct_from(
            {"id": session_id, "status": status}, "sk"
        )

    async def list_async(params: dict[str, Any]) -> Any:
        assert params["customer"] == str(CUSTOMER_ID)
        return a_page(*[session(*found) for found in sessions])

    async def expire_async(session_id: str) -> Any:
        if session_id in (paid_meanwhile or set()):
            raise stripe.InvalidRequestError(  # type: ignore[no-untyped-call]
                "not open", None
            )
        expired.append(session_id)

    async def retrieve_async(session_id: str) -> Any:
        return session(session_id, "complete")

    client = client_with(
        checkout=SimpleNamespace(
            sessions=SimpleNamespace(
                list_async=list_async,
                expire_async=expire_async,
                retrieve_async=retrieve_async,
            )
        )
    )
    latest = asyncio.run(client.expire_open_checkout_sessions(CUSTOMER_ID))
    return latest, expired


def test_only_the_open_checkouts_are_ended_and_the_latest_is_named() -> None:
    latest, expired = expire_checkouts(
        [("cs_3", "complete"), ("cs_2", "open"), ("cs_1", "expired")]
    )

    assert latest == StripeCheckoutSessionId("cs_3")
    assert expired == ["cs_2"]


def test_a_checkout_paid_while_it_was_being_ended_is_no_failure() -> None:
    latest, expired = expire_checkouts(
        [("cs_2", "open"), ("cs_1", "open")], paid_meanwhile={"cs_2"}
    )

    assert latest == StripeCheckoutSessionId("cs_2")
    assert expired == ["cs_1"]


def test_a_customer_with_no_checkout_has_nothing_to_end() -> None:
    assert expire_checkouts([]) == (None, [])


def a_subscriptions_api(status: str, cancelled: list[str]) -> Any:
    async def retrieve_async(subscription_id: str) -> Any:
        return stripe.Subscription.construct_from(
            {"id": subscription_id, "status": status}, "sk"
        )

    async def cancel_async(subscription_id: str) -> Any:
        cancelled.append(subscription_id)

    return SimpleNamespace(retrieve_async=retrieve_async, cancel_async=cancel_async)


def an_updating_api(updated: list[tuple[str, dict[str, Any]]]) -> Any:
    async def update_async(object_id: str, params: dict[str, Any]) -> Any:
        updated.append((object_id, params))

    return SimpleNamespace(update_async=update_async)


def test_a_customer_is_stamped_with_where_this_deployment_is() -> None:
    updated: list[tuple[str, dict[str, Any]]] = []
    client = client_with(customers=an_updating_api(updated))

    asyncio.run(client.stamp_customer(StripeCustomerId("cus_Checkout")))

    assert updated == [
        (
            "cus_Checkout",
            {
                "metadata": {
                    "thrive_instance": "main",
                    "thrive_env": "local",
                    "thrive_universe": "dev",
                }
            },
        )
    ]


def test_an_invoice_is_stamped_with_where_this_deployment_is() -> None:
    updated: list[tuple[str, dict[str, Any]]] = []
    client = client_with(invoices=an_updating_api(updated))

    asyncio.run(client.stamp_invoice(StripeInvoiceId("in_1Test")))

    assert updated[0][0] == "in_1Test"
    assert set(updated[0][1]["metadata"]) == {
        "thrive_instance",
        "thrive_env",
        "thrive_universe",
    }


def test_a_subscription_is_stamped_with_where_this_deployment_is() -> None:
    updated: list[tuple[str, dict[str, Any]]] = []
    client = client_with(subscriptions=an_updating_api(updated))

    asyncio.run(client.stamp_subscription(SUBSCRIPTION_ID))

    assert updated[0][0] == "sub_1TestHostedMonthly"
    assert set(updated[0][1]["metadata"]) == {
        "thrive_instance",
        "thrive_env",
        "thrive_universe",
    }


def test_a_subscription_is_cancelled_now() -> None:
    cancelled: list[str] = []
    client = client_with(subscriptions=a_subscriptions_api("active", cancelled))

    asyncio.run(client.cancel_subscription(SUBSCRIPTION_ID))

    assert cancelled == ["sub_1TestHostedMonthly"]


def test_a_subscription_that_is_already_canceled_is_left_alone() -> None:
    cancelled: list[str] = []
    client = client_with(subscriptions=a_subscriptions_api("canceled", cancelled))

    asyncio.run(client.cancel_subscription(SUBSCRIPTION_ID))

    assert cancelled == []


def test_a_subscription_that_went_away_while_cancelling_is_not_an_error() -> None:
    async def retrieve_async(subscription_id: str) -> Any:
        return stripe.Subscription.construct_from(
            {"id": subscription_id, "status": "active"}, "sk"
        )

    async def cancel_async(subscription_id: str) -> Any:
        raise stripe.InvalidRequestError(  # type: ignore[no-untyped-call]
            "No such subscription", param="id", code="resource_missing"
        )

    client = client_with(
        subscriptions=SimpleNamespace(
            retrieve_async=retrieve_async, cancel_async=cancel_async
        )
    )

    asyncio.run(client.cancel_subscription(SUBSCRIPTION_ID))


def test_any_other_failure_to_cancel_is_raised() -> None:
    async def retrieve_async(subscription_id: str) -> Any:
        return stripe.Subscription.construct_from(
            {"id": subscription_id, "status": "active"}, "sk"
        )

    async def cancel_async(subscription_id: str) -> Any:
        raise stripe.InvalidRequestError(  # type: ignore[no-untyped-call]
            "Nope", param="id", code="other"
        )

    client = client_with(
        subscriptions=SimpleNamespace(
            retrieve_async=retrieve_async, cancel_async=cancel_async
        )
    )

    with pytest.raises(stripe.InvalidRequestError):
        asyncio.run(client.cancel_subscription(SUBSCRIPTION_ID))


def test_the_open_subscriptions_of_a_customer_are_listed_page_by_page() -> None:
    asked: list[dict[str, Any]] = []

    async def list_async(params: dict[str, Any]) -> Any:
        asked.append(params)
        if "starting_after" not in params:
            return a_page(
                stripe.Subscription.construct_from({"id": "sub_1"}, "sk"),
                stripe.Subscription.construct_from({"id": "sub_2"}, "sk"),
                has_more=True,
            )
        return a_page(stripe.Subscription.construct_from({"id": "sub_3"}, "sk"))

    client = client_with(subscriptions=SimpleNamespace(list_async=list_async))

    ids = asyncio.run(client.list_open_subscription_ids(CUSTOMER_ID))

    assert [str(i) for i in ids] == ["sub_1", "sub_2", "sub_3"]
    assert [a["customer"] for a in asked] == ["cus_TestHosted", "cus_TestHosted"]
    assert asked[1]["starting_after"] == "sub_2"


# The fake Stripe


class _FakeStripe(StripeClient):
    """Answers what the mirror asks, and counts the asking."""

    @property
    def origin(self) -> StripeOrigin:
        return ORIGIN

    def __init__(self) -> None:
        self.portal_url: URL | None = None
        self.subscription = StripeSubscriptionSnapshot(
            subscription_id=SUBSCRIPTION_ID,
            customer_id=CUSTOMER_ID,
            status=SubscriptionStatus.ACTIVE,
            price_lookup_key=PriceLookupKey.HOSTED_MONTHLY,
            current_period_end=PERIOD_END,
            cancel_at_period_end=False,
            licensee_name=None,
            origin=None,
        )
        self.customer = StripeCustomerSnapshot(
            customer_id=CUSTOMER_ID,
            email=EmailAddress("ada@example.com"),
            name="Ada Lovelace",
            origin=None,
        )
        self.subscription_reads = 0
        self.fail = False

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
        return real_client().construct_event(payload, signature_header)

    @property
    def portal_login_url(self) -> URL | None:
        return self.portal_url

    async def create_self_hosted_checkout_session(
        self,
        licensee_name: LicenseeName,
        success_url: SystemUrl,
        cancel_url: SystemUrl,
    ) -> URL:
        raise NotImplementedError

    async def retrieve_checkout_session(
        self, session_id: StripeCheckoutSessionId
    ) -> StripeCheckoutSessionSnapshot | None:
        raise NotImplementedError

    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        self.subscription_reads += 1
        if self.fail:
            raise RuntimeError("Stripe is down")
        return self.subscription

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        return self.customer

    async def list_open_subscription_ids(
        self, customer_id: StripeCustomerId | None = None
    ) -> list[StripeSubscriptionId]:
        return []

    async def list_paid_invoices(
        self, subscription_id: StripeSubscriptionId
    ) -> list[StripeInvoiceSnapshot]:
        return []

    async def find_fully_refunded_invoice(
        self, charge_id: StripeChargeId
    ) -> StripeInvoiceId | None:
        return None

    async def retrieve_invoice_page_url(
        self, invoice_id: StripeInvoiceId
    ) -> URL | None:
        raise NotImplementedError

    async def create_customer(
        self,
        email: EmailAddress,
        name: str,
        user_ref_id: EntityId,
        test_clock_id: str | None = None,
    ) -> StripeCustomerId:
        raise NotImplementedError

    async def expire_open_checkout_sessions(
        self, customer_id: StripeCustomerId
    ) -> StripeCheckoutSessionId | None:
        raise NotImplementedError

    async def create_checkout_session(
        self,
        customer_id: StripeCustomerId,
        price_lookup_key: PriceLookupKey,
        customer_ref_id: EntityId,
        licensee_name: LicenseeName | None,
        success_url: SystemUrl,
        cancel_url: SystemUrl,
        previous_session_id: StripeCheckoutSessionId | None,
    ) -> URL:
        raise NotImplementedError

    async def create_portal_session(
        self, customer_id: StripeCustomerId, return_url: SystemUrl
    ) -> URL:
        raise NotImplementedError

    async def stamp_customer(self, customer_id: StripeCustomerId) -> None:
        raise NotImplementedError

    async def stamp_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        raise NotImplementedError

    async def stamp_invoice(self, invoice_id: StripeInvoiceId) -> None:
        raise NotImplementedError

    async def cancel_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        raise NotImplementedError


# The mirror


@dataclass
class World:
    """A database with the repositories commerce needs, and a fake Stripe."""

    uow: DomainUnitOfWork
    customers: SqliteCustomerRepository
    subscriptions: SqliteSubscriptionRepository
    issued_licenses: SqliteIssuedLicenseRepository
    events: SqliteStripeEventRepository
    stripe: _FakeStripe = field(default_factory=_FakeStripe)

    async def receive(
        self, name: str, *, signature: str | None = "signed", body: bytes | None = None
    ) -> StripeWebhookOutcome:
        """Have a delivery received, as the webhooks service hands it over.

        `signature` is what is sent as the header: "signed" for a good one over
        the body, None for no header, and anything else as it is. `body` is sent
        in place of the event `name` is of.
        """
        payload = event_body(name) if body is None else body
        header = sign(payload) if signature == "signed" else signature
        use_case = object.__new__(ReceiveStripeWebhookUseCase)
        use_case._ports = cast(  # type: ignore[misc]
            Any,
            SimpleNamespace(
                domain_storage_engine=_Engine(self.uow),
                stripe_client=self.stripe,
                email_sender=SimpleNamespace(),
            ),
        )
        use_case._global_properties = cast(  # type: ignore[misc]
            Any, SimpleNamespace(license_signing_key=SIGNING_KEY)
        )
        result = await use_case._execute(
            NoOpProgressReporter(),
            JupiterGuestMutationContext(
                auth_token=None, domain_context=context_at(NOW)
            ),
            ReceiveStripeWebhookArgs(
                payload=StripeWebhookPayload(payload.decode()),
                signature=None if header is None else StripeSignatureHeader(header),
            ),
        )
        return result.outcome


class _Engine:
    """Hands out the one unit of work of the test."""

    def __init__(self, uow: DomainUnitOfWork) -> None:
        self._uow = uow

    @asynccontextmanager
    async def get_unit_of_work(self) -> AsyncIterator[DomainUnitOfWork]:
        yield self._uow


@asynccontextmanager
async def world() -> AsyncIterator[World]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        json_serializer=lambda *a, **kw: json.dumps(to_jsonable_python(*a, **kw)),
    )
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)
    metadata = MetaData()
    async with engine.begin() as connection:
        domains = SqliteCommerceDomainRepository(registry, connection, metadata)
        customers = SqliteCustomerRepository(registry, connection, metadata)
        subscriptions = SqliteSubscriptionRepository(registry, connection, metadata)
        issued = SqliteIssuedLicenseRepository(registry, connection, metadata)
        events = SqliteStripeEventRepository(registry, connection, metadata)
        users = SqliteUserRepository(registry, connection, metadata)
        license_domains = SqliteLicenseDomainRepository(registry, connection, metadata)
        licenses = SqliteLicenseRepository(registry, connection, metadata)
        await connection.run_sync(metadata.create_all)
        # The one row the migration writes.
        await connection.execute(
            insert(domains._table).values(
                ref_id=THE_COMMERCE_DOMAIN_REF_ID.as_int(),
                version=1,
                archived=False,
                archival_reason=None,
                created_time=NOW.the_ts,
                last_modified_time=NOW.the_ts,
                archived_time=None,
            )
        )
        by_type: dict[Any, Any] = {
            CommerceDomainRepository: domains,
            CustomerRepository: customers,
            SubscriptionRepository: subscriptions,
            IssuedLicenseRepository: issued,
            StripeEventRepository: events,
            UserRepository: users,
            LicenseRepository: licenses,
        }
        by_entity: dict[Any, Any] = {
            CommerceDomain: domains,
            Customer: customers,
            Subscription: subscriptions,
            IssuedLicense: issued,
            StripeEvent: events,
            User: users,
            LicenseDomain: license_domains,
            License: licenses,
        }
        uow = cast(
            DomainUnitOfWork,
            SimpleNamespace(
                get=lambda repo_type: by_type[repo_type],
                get_for=lambda entity_type: by_entity[entity_type],
            ),
        )
        yield World(uow, customers, subscriptions, issued, events)
    await engine.dispose()


def run(coro: Any) -> Any:
    return asyncio.run(coro)


def test_the_first_event_of_a_subscription_makes_the_mirror() -> None:
    async def scenario() -> None:
        async with world() as w:
            outcome = await w.receive("customer_subscription_updated")

            assert outcome == StripeWebhookOutcome.HANDLED
            customer = await w.customers.find_by_stripe_customer_id(CUSTOMER_ID)
            assert customer is not None
            assert customer.user_ref_id is None
            assert str(customer.email) == "ada@example.com"
            assert str(customer.name) == "Ada Lovelace"
            subscription = await w.subscriptions.find_by_stripe_subscription_id(
                SUBSCRIPTION_ID
            )
            assert subscription is not None
            assert subscription.customer_ref_id == customer.ref_id
            assert subscription.channel == LicenseChannel.HOSTED
            assert subscription.price_lookup_key == PriceLookupKey.HOSTED_MONTHLY
            assert subscription.status == SubscriptionStatus.ACTIVE
            assert subscription.current_period_end == PERIOD_END
            assert not subscription.cancel_at_period_end
            assert subscription.last_synced_at == NOW
            event = await w.events.find_by_stripe_event_id(
                StripeEventId("evt_1TestSubscriptionUpdated")
            )
            assert event is not None
            assert event.event_type == StripeEventType.CUSTOMER_SUBSCRIPTION_UPDATED

    run(scenario())


def test_a_delivery_with_a_bad_signature_is_refused_and_changes_nothing() -> None:
    async def scenario() -> None:
        async with world() as w:
            with pytest.raises(InputValidationError, match="not signed"):
                await w.receive("invoice_paid", signature="t=1,v1=nope")

            assert w.stripe.subscription_reads == 0
            assert (
                await w.events.find_by_stripe_event_id(
                    StripeEventId("evt_1TestInvoicePaid")
                )
            ) is None

    run(scenario())


def test_the_use_case_refuses_a_delivery_with_no_signature() -> None:
    async def scenario() -> None:
        async with world() as w:
            with pytest.raises(InputValidationError, match="not signed"):
                await w.receive("invoice_paid", signature=None)

            assert w.stripe.subscription_reads == 0

    run(scenario())


def test_an_event_of_a_type_commerce_does_not_act_on_is_ignored() -> None:
    async def scenario() -> None:
        async with world() as w:
            outcome = await w.receive(
                "", body=signed_event_of_type("customer.created"), signature="signed"
            )

            assert outcome == StripeWebhookOutcome.IGNORED
            assert w.stripe.subscription_reads == 0
            assert (
                await w.events.find_by_stripe_event_id(StripeEventId("evt_1TestOther"))
            ) is None

    run(scenario())


def test_an_event_that_comes_twice_is_handled_once() -> None:
    async def scenario() -> None:
        async with world() as w:
            await w.receive("invoice_paid")
            reads_after_first = w.stripe.subscription_reads

            outcome = await w.receive("invoice_paid")

            assert outcome == StripeWebhookOutcome.DUPLICATE
            assert w.stripe.subscription_reads == reads_after_first

    run(scenario())


def test_a_later_event_brings_the_mirror_up_to_date() -> None:
    async def scenario() -> None:
        async with world() as w:
            await w.receive("customer_subscription_updated")
            w.stripe.subscription = StripeSubscriptionSnapshot(
                subscription_id=SUBSCRIPTION_ID,
                customer_id=CUSTOMER_ID,
                status=SubscriptionStatus.PAST_DUE,
                price_lookup_key=PriceLookupKey.HOSTED_YEARLY,
                current_period_end=PERIOD_END.add_minutes(60),
                cancel_at_period_end=True,
                licensee_name=None,
                origin=None,
            )
            w.stripe.customer = StripeCustomerSnapshot(
                customer_id=CUSTOMER_ID,
                email=EmailAddress("ada@new.example.com"),
                name=None,
                origin=None,
            )

            await w.receive("invoice_paid")

            subscriptions = await w.subscriptions.find_all(
                parent_ref_id=THE_COMMERCE_DOMAIN_REF_ID
            )
            assert len(subscriptions) == 1
            assert subscriptions[0].status == SubscriptionStatus.PAST_DUE
            assert subscriptions[0].price_lookup_key == PriceLookupKey.HOSTED_YEARLY
            assert subscriptions[0].cancel_at_period_end
            assert subscriptions[0].current_period_end == PERIOD_END.add_minutes(60)
            customers = await w.customers.find_all(
                parent_ref_id=THE_COMMERCE_DOMAIN_REF_ID
            )
            assert len(customers) == 1
            assert str(customers[0].email) == "ada@new.example.com"
            assert str(customers[0].name) == "ada@new.example.com"

    run(scenario())


def test_a_customer_that_is_a_user_keeps_the_user() -> None:
    async def scenario() -> None:
        async with world() as w:
            made_at_checkout = await w.customers.create(
                Customer.new_customer(
                    context_at(NOW),
                    commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                    stripe_customer_id=CUSTOMER_ID,
                    user_ref_id=EntityId("42"),
                    email=None,
                    stripe_name=None,
                )
            )

            await w.receive("checkout_session_completed")

            customer = await w.customers.find_by_stripe_customer_id(CUSTOMER_ID)
            assert customer is not None
            assert customer.ref_id == made_at_checkout.ref_id
            assert customer.user_ref_id == EntityId("42")
            assert (await w.customers.find_by_user_ref_id(EntityId("42"))) is not None

    run(scenario())


def test_a_subscription_of_a_price_we_do_not_sell_is_left_alone() -> None:
    async def scenario() -> None:
        async with world() as w:
            w.stripe.subscription = StripeSubscriptionSnapshot(
                subscription_id=SUBSCRIPTION_ID,
                customer_id=CUSTOMER_ID,
                status=SubscriptionStatus.ACTIVE,
                price_lookup_key=None,
                current_period_end=PERIOD_END,
                cancel_at_period_end=False,
                licensee_name=None,
                origin=None,
            )

            outcome = await w.receive("invoice_paid")

            assert outcome == StripeWebhookOutcome.HANDLED
            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is None
            assert (await w.customers.find_by_stripe_customer_id(CUSTOMER_ID)) is None
            assert (
                await w.events.find_by_stripe_event_id(
                    StripeEventId("evt_1TestInvoicePaid")
                )
            ) is not None

    run(scenario())


def test_a_subscription_stamped_by_another_deployment_is_left_alone() -> None:
    async def scenario() -> None:
        async with world() as w:
            w.stripe.subscription = dataclasses.replace(
                w.stripe.subscription, origin=OTHER_ORIGIN
            )

            outcome = await w.receive("invoice_paid")

            assert outcome == StripeWebhookOutcome.HANDLED
            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is None
            assert (await w.customers.find_by_stripe_customer_id(CUSTOMER_ID)) is None

    run(scenario())


def test_a_customer_stamped_by_another_deployment_is_left_alone() -> None:
    async def scenario() -> None:
        async with world() as w:
            w.stripe.customer = dataclasses.replace(
                w.stripe.customer, origin=OTHER_ORIGIN
            )

            await w.receive("invoice_paid")

            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is None
            assert (await w.customers.find_by_stripe_customer_id(CUSTOMER_ID)) is None

    run(scenario())


@pytest.mark.parametrize("origin", [ORIGIN, None])
def test_what_this_deployment_stamped_or_nobody_did_is_taken(
    origin: StripeOrigin | None,
) -> None:
    async def scenario() -> None:
        async with world() as w:
            w.stripe.subscription = dataclasses.replace(
                w.stripe.subscription, origin=origin
            )
            w.stripe.customer = dataclasses.replace(w.stripe.customer, origin=origin)

            await w.receive("invoice_paid")

            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is not None

    run(scenario())


def test_the_name_a_license_is_for_comes_from_the_subscription() -> None:
    async def scenario() -> None:
        async with world() as w:
            w.stripe.subscription = StripeSubscriptionSnapshot(
                subscription_id=SUBSCRIPTION_ID,
                customer_id=CUSTOMER_ID,
                status=SubscriptionStatus.ACTIVE,
                price_lookup_key=PriceLookupKey.SELFHOSTED_YEARLY,
                current_period_end=PERIOD_END,
                cancel_at_period_end=False,
                licensee_name=LicenseeName("The Smiths"),
                origin=None,
            )

            await w.receive("checkout_session_completed")

            subscription = await w.subscriptions.find_by_stripe_subscription_id(
                SUBSCRIPTION_ID
            )
            assert subscription is not None
            assert subscription.channel == LicenseChannel.SELF_HOSTED
            assert str(subscription.licensee_name) == "The Smiths"

    run(scenario())


def test_an_event_that_names_no_subscription_is_only_noted() -> None:
    async def scenario() -> None:
        async with world() as w:
            outcome = await w.receive("charge_refunded")

            assert outcome == StripeWebhookOutcome.HANDLED
            assert w.stripe.subscription_reads == 0
            assert (
                await w.events.find_by_stripe_event_id(
                    StripeEventId("evt_1TestChargeRefunded")
                )
            ) is not None

    run(scenario())


def test_an_event_is_not_noted_as_handled_when_stripe_fails() -> None:
    async def scenario() -> None:
        async with world() as w:
            w.stripe.fail = True

            with pytest.raises(RuntimeError, match="Stripe is down"):
                await w.receive("invoice_paid")

            assert (
                await w.events.find_by_stripe_event_id(
                    StripeEventId("evt_1TestInvoicePaid")
                )
            ) is None

            # And the next delivery goes through.
            w.stripe.fail = False
            assert await w.receive("invoice_paid") == StripeWebhookOutcome.HANDLED
            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is not None

    run(scenario())


# What is issued


def test_an_issued_license_is_revoked_once() -> None:
    issued = IssuedLicense.new_issued_license(
        context_at(NOW),
        commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
        subscription_ref_id=EntityId("3"),
        stripe_invoice_id=StripeInvoiceId("in_1TestInvoice"),
        channel=LicenseChannel.HOSTED,
        seats=LicenseSeats(1),
        starts_at=NOW,
        ends_at=PERIOD_END,
        token=LicenseTokenText("header.payload.signature"),
        jti=LicenseJti.new_jti(),
    )
    assert not issued.is_revoked

    revoked = issued.revoke(context_at(NOW.add_minutes(10)))
    revoked_again = revoked.revoke(context_at(NOW.add_minutes(20)))

    assert revoked.is_revoked
    assert revoked.revoked_at == NOW.add_minutes(10)
    assert revoked_again is revoked
