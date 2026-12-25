"""Tests for the client that talks to Stripe: reading what it sends, and asking it for more."""

import asyncio
import json
import time
from types import SimpleNamespace
from typing import Any, cast

import pytest
import stripe
from jupiter.core.commerce.impl.stripe_stripe_client import StripeStripeClient
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.customer.stripe_checkout_session_id import (
    StripeCheckoutSessionId,
)
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.customer.stripe_customer_snapshot import (
    StripeCustomerSnapshot,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.issued_license.stripe_invoice_snapshot import (
    StripeInvoiceSnapshot,
)
from jupiter.core.commerce.sub.stripe_event.stripe_charge_id import StripeChargeId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.commerce.testing.commerce_world import NOW
from jupiter.core.commerce.testing.stripe_events import (
    CUSTOMER_ID,
    ORIGIN,
    SUBSCRIPTION_ID,
    event_body,
    real_client,
    sign,
    signed_event_of_type,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp

PERIOD_END = Timestamp.from_unix_timestamp(1_802_592_000)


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


# What the client stamps on what it makes, and reads back.
TAGS = {
    "thrive_instance": "main",
    "thrive_env": "local",
    "thrive_universe": "dev",
}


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


def test_an_event_of_a_type_commerce_does_not_act_on_is_not_read() -> None:
    payload = signed_event_of_type("customer.created")

    assert real_client().construct_event(payload, sign(payload)) is None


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


def test_the_client_is_where_it_was_made_for() -> None:
    assert real_client().origin == ORIGIN


def test_with_no_webhook_secret_no_event_is_read() -> None:
    client = StripeStripeClient(
        api_key="sk_test_unused",
        webhook_secret=None,
        origin=ORIGIN,
        managed_payments=False,
        portal_login_url=None,
    )
    payload = event_body("charge_refunded")

    with pytest.raises(StripeClient.NotConfiguredError, match="no webhook secret"):
        client.construct_event(payload, sign(payload))


def test_the_open_subscriptions_of_everyone_are_listed() -> None:
    asked: list[dict[str, Any]] = []

    async def list_async(params: dict[str, Any]) -> Any:
        asked.append(params)
        return a_page(stripe.Subscription.construct_from({"id": "sub_1"}, "sk"))

    client = client_with(subscriptions=SimpleNamespace(list_async=list_async))

    ids = asyncio.run(client.list_open_subscription_ids())

    assert [str(i) for i in ids] == ["sub_1"]
    assert "customer" not in asked[0]


def test_a_refunded_charge_with_no_payment_is_not_traced() -> None:
    async def retrieve_async(charge_id: str) -> Any:
        return stripe.Charge.construct_from(
            {"id": charge_id, "refunded": True, "payment_intent": None}, "sk"
        )

    client = client_with(charges=SimpleNamespace(retrieve_async=retrieve_async))

    assert (
        asyncio.run(client.find_fully_refunded_invoice(StripeChargeId("ch_1"))) is None
    )


def test_a_payment_that_names_no_invoice_is_passed_over() -> None:
    async def retrieve_async(charge_id: str) -> Any:
        return stripe.Charge.construct_from(
            {
                "id": charge_id,
                "refunded": True,
                "payment_intent": {"id": "pi_1Test", "object": "payment_intent"},
            },
            "sk",
        )

    async def list_async(params: dict[str, Any]) -> Any:
        return a_page(
            stripe.InvoicePayment.construct_from({"id": "inpay_0"}, "sk"),
            stripe.InvoicePayment.construct_from(
                {"id": "inpay_1", "invoice": {"id": "in_1Test"}}, "sk"
            ),
        )

    client = client_with(
        charges=SimpleNamespace(retrieve_async=retrieve_async),
        invoice_payments=SimpleNamespace(list_async=list_async),
    )

    found = asyncio.run(client.find_fully_refunded_invoice(StripeChargeId("ch_1")))

    assert found == StripeInvoiceId("in_1Test")


def test_a_checkout_that_is_still_open_after_failing_to_end_is_an_error() -> None:
    async def list_async(params: dict[str, Any]) -> Any:
        return a_page(
            stripe.checkout.Session.construct_from(
                {"id": "cs_1", "status": "open"}, "sk"
            )
        )

    async def expire_async(session_id: str) -> Any:
        raise stripe.InvalidRequestError(  # type: ignore[no-untyped-call]
            "try again", None
        )

    async def retrieve_async(session_id: str) -> Any:
        return stripe.checkout.Session.construct_from(
            {"id": session_id, "status": "open"}, "sk"
        )

    client = client_with(
        checkout=SimpleNamespace(
            sessions=SimpleNamespace(
                list_async=list_async,
                expire_async=expire_async,
                retrieve_async=retrieve_async,
            )
        )
    )

    with pytest.raises(stripe.InvalidRequestError):
        asyncio.run(client.expire_open_checkout_sessions(CUSTOMER_ID))


def _a_client_making_sessions_with_no_url() -> StripeStripeClient:
    async def list_prices(params: dict[str, Any]) -> Any:
        return a_page(stripe.Price.construct_from({"id": "price_1"}, "sk"))

    async def create_session(params: dict[str, Any], **kwargs: Any) -> Any:
        return stripe.checkout.Session.construct_from({"id": "cs_1", "url": None}, "sk")

    return client_with(
        prices=SimpleNamespace(list_async=list_prices),
        checkout=SimpleNamespace(sessions=SimpleNamespace(create_async=create_session)),
    )


def test_a_checkout_session_with_no_url_is_an_error() -> None:
    client = _a_client_making_sessions_with_no_url()
    url = SystemUrl("https://app.example.com/back")

    with pytest.raises(RuntimeError, match="no URL"):
        asyncio.run(
            client.create_checkout_session(
                CUSTOMER_ID,
                PriceLookupKey.HOSTED_MONTHLY,
                EntityId("7"),
                None,
                url,
                url,
                None,
            )
        )
    with pytest.raises(RuntimeError, match="no URL"):
        asyncio.run(
            client.create_self_hosted_checkout_session(
                LicenseeName("The Smiths"), url, url
            )
        )


def test_the_portal_is_opened_for_the_customer() -> None:
    asked: list[dict[str, Any]] = []

    async def create_async(params: dict[str, Any]) -> Any:
        asked.append(params)
        return stripe.billing_portal.Session.construct_from(
            {"id": "bps_1", "url": "https://billing.stripe.com/p/session/1"}, "sk"
        )

    client = client_with(
        billing_portal=SimpleNamespace(
            sessions=SimpleNamespace(create_async=create_async)
        )
    )

    url = asyncio.run(
        client.create_portal_session(
            CUSTOMER_ID, SystemUrl("https://app.example.com/account")
        )
    )

    assert url == URL("https://billing.stripe.com/p/session/1")
    assert asked == [
        {"customer": "cus_TestHosted", "return_url": "https://app.example.com/account"}
    ]


def test_a_licensee_name_that_is_not_one_is_left_out() -> None:
    raw = subscription_object()
    raw["metadata"] = {**raw.get("metadata", {}), "licensee_name": "x" * 1000}

    assert read_subscription(raw).licensee_name is None
