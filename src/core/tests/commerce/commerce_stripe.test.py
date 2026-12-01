"""Tests for the Stripe foundation of commerce: the webhook and the mirror.

The webhook tests use test-mode events (src/core/tests/commerce/events), signed
with a made-up secret the way Stripe signs with the endpoint's. The mirror tests
run against real repositories over an in-memory SQLite database, with a fake
Stripe to answer what the mirror asks.
"""

import asyncio
import hashlib
import hmac
import json
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import jupiter.core
import pytest
from jupiter.core.commerce.customer.root import Customer, CustomerRepository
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
from jupiter.core.commerce.invalid_stripe_signature_error import (
    InvalidStripeSignatureError,
)
from jupiter.core.commerce.issued_license.root import (
    IssuedLicense,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.service.receive_stripe_webhook import (
    ReceiveStripeWebhookService,
)
from jupiter.core.commerce.stripe_api_version import STRIPE_API_VERSION
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.stripe_customer_snapshot import StripeCustomerSnapshot
from jupiter.core.commerce.stripe_event.root import StripeEvent, StripeEventRepository
from jupiter.core.commerce.stripe_event_id import StripeEventId
from jupiter.core.commerce.stripe_event_type import (
    HANDLED_STRIPE_EVENT_TYPES,
    StripeEventType,
)
from jupiter.core.commerce.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.stripe_not_configured_error import StripeNotConfiguredError
from jupiter.core.commerce.stripe_subscription_id import StripeSubscriptionId
from jupiter.core.commerce.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.stripe_webhook_event import StripeWebhookEvent
from jupiter.core.commerce.subscription.root import Subscription, SubscriptionRepository
from jupiter.core.commerce.subscription_status import SubscriptionStatus
from jupiter.core.commerce.use_case.handle_stripe_event import (
    HandleStripeEventArgs,
    HandleStripeEventUseCase,
)
from jupiter.core.config import JupiterBackgroundMutationContext
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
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

SUBSCRIPTION_ID = StripeSubscriptionId("sub_1TestHostedMonthly")
CUSTOMER_ID = StripeCustomerId("cus_TestHosted")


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


def real_client() -> StripeStripeClient:
    return StripeStripeClient(api_key="sk_test_unused", webhook_secret=WEBHOOK_SECRET)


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

    with pytest.raises(InvalidStripeSignatureError):
        real_client().construct_event(payload, header)


def test_a_body_changed_after_signing_is_refused() -> None:
    payload = event_body("invoice_paid")
    header = sign(payload)

    with pytest.raises(InvalidStripeSignatureError):
        real_client().construct_event(payload.replace(b"500", b"1"), header)


def test_an_old_delivery_is_refused() -> None:
    payload = event_body("invoice_paid")
    an_hour_ago = int(time.time()) - 3600

    with pytest.raises(InvalidStripeSignatureError):
        real_client().construct_event(payload, sign(payload, at=an_hour_ago))


def test_a_delivery_with_no_signature_is_refused() -> None:
    with pytest.raises(InvalidStripeSignatureError):
        real_client().construct_event(event_body("invoice_paid"), None)


def test_a_signed_body_that_is_not_json_is_refused() -> None:
    payload = b"definitely not json"

    with pytest.raises(InvalidStripeSignatureError):
        real_client().construct_event(payload, sign(payload))


def test_the_noop_client_does_not_sell() -> None:
    client = NoopStripeClient()

    with pytest.raises(StripeNotConfiguredError):
        client.construct_event(b"{}", None)
    with pytest.raises(StripeNotConfiguredError):
        asyncio.run(client.retrieve_subscription(SUBSCRIPTION_ID))
    with pytest.raises(StripeNotConfiguredError):
        asyncio.run(client.retrieve_customer(CUSTOMER_ID))


def test_the_webhook_endpoint_asks_for_the_events_commerce_handles() -> None:
    terraform = (Path(__file__).parents[4] / "infra" / "terraform.tf").read_text()
    asked_for = {
        raw
        for raw in (str(t) for t in HANDLED_STRIPE_EVENT_TYPES)
        if f'"{raw}"' in terraform
    }

    assert asked_for == {str(t) for t in HANDLED_STRIPE_EVENT_TYPES}


def test_terraform_and_the_client_talk_the_same_api_version() -> None:
    terraform = (Path(__file__).parents[4] / "infra" / "terraform.tf").read_text()

    assert f'stripe_api_version = "{STRIPE_API_VERSION}"' in terraform


def test_the_use_case_args_can_be_recorded() -> None:
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)
    args = HandleStripeEventArgs(
        event_id=StripeEventId("evt_1"),
        event_type=StripeEventType("invoice.paid"),
        subscription_id=SUBSCRIPTION_ID,
        invoice_id=StripeInvoiceId("in_1"),
    )

    encoded = registry.db_encode(args, EventStoreRealm)

    assert json.loads(json.dumps(to_jsonable_python(encoded))) == {
        "event_id": "evt_1",
        "event_type": "invoice.paid",
        "subscription_id": "sub_1TestHostedMonthly",
        "invoice_id": "in_1",
    }


# The receiver of the webhook


class _FakeStripe(StripeClient):
    """Answers what the mirror asks, and counts the asking."""

    def __init__(self) -> None:
        self.subscription = StripeSubscriptionSnapshot(
            subscription_id=SUBSCRIPTION_ID,
            customer_id=CUSTOMER_ID,
            status=SubscriptionStatus.ACTIVE,
            price_lookup_key="hosted_monthly",
            current_period_end=PERIOD_END,
            cancel_at_period_end=False,
            metadata={},
        )
        self.customer = StripeCustomerSnapshot(
            customer_id=CUSTOMER_ID,
            email="ada@example.com",
            name="Ada Lovelace",
            metadata={},
        )
        self.subscription_reads = 0
        self.fail = False

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent:
        return real_client().construct_event(payload, signature_header)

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


def test_the_receiver_hands_on_a_signed_event() -> None:
    handled: list[HandleStripeEventArgs] = []

    async def handle(args: HandleStripeEventArgs) -> None:
        handled.append(args)

    payload = event_body("invoice_paid")
    receiver = ReceiveStripeWebhookService(_FakeStripe(), handle)

    accepted = asyncio.run(receiver.do_it(payload, sign(payload)))

    assert accepted
    assert handled == [
        HandleStripeEventArgs(
            event_id=StripeEventId("evt_1TestInvoicePaid"),
            event_type=StripeEventType("invoice.paid"),
            subscription_id=SUBSCRIPTION_ID,
            invoice_id=StripeInvoiceId("in_1TestInvoice"),
        )
    ]


def test_the_receiver_refuses_an_unsigned_event_and_handles_nothing() -> None:
    handled: list[HandleStripeEventArgs] = []

    async def handle(args: HandleStripeEventArgs) -> None:
        handled.append(args)

    receiver = ReceiveStripeWebhookService(_FakeStripe(), handle)

    accepted = asyncio.run(receiver.do_it(event_body("invoice_paid"), "t=1,v1=nope"))

    assert not accepted
    assert handled == []


def test_the_receiver_lets_a_failure_through_so_stripe_tries_again() -> None:
    async def handle(args: HandleStripeEventArgs) -> None:
        raise RuntimeError("the database is down")

    payload = event_body("invoice_paid")
    receiver = ReceiveStripeWebhookService(_FakeStripe(), handle)

    with pytest.raises(RuntimeError, match="the database is down"):
        asyncio.run(receiver.do_it(payload, sign(payload)))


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

    async def handle(
        self,
        event_id: str,
        event_type: str,
        *,
        subscription_id: StripeSubscriptionId | None = SUBSCRIPTION_ID,
    ) -> bool:
        """Have an event handled, as the webhook does. Whether it was a repeat."""
        use_case = object.__new__(HandleStripeEventUseCase)
        use_case._ports = cast(  # type: ignore[misc]
            Any,
            SimpleNamespace(
                domain_storage_engine=_Engine(self.uow), stripe_client=self.stripe
            ),
        )
        use_case._time_provider = SimpleNamespace(  # type: ignore[misc]
            get_current_time=lambda: NOW
        )
        result = await use_case._execute(
            JupiterBackgroundMutationContext(domain_context=context_at(NOW)),
            HandleStripeEventArgs(
                event_id=StripeEventId(event_id),
                event_type=StripeEventType(event_type),
                subscription_id=subscription_id,
                invoice_id=None,
            ),
        )
        return result.was_duplicate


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
        }
        by_entity: dict[Any, Any] = {
            CommerceDomain: domains,
            Customer: customers,
            Subscription: subscriptions,
            IssuedLicense: issued,
            StripeEvent: events,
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
            was_duplicate = await w.handle("evt_1", "customer.subscription.updated")

            assert not was_duplicate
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
            event = await w.events.find_by_stripe_event_id(StripeEventId("evt_1"))
            assert event is not None
            assert event.event_type == StripeEventType("customer.subscription.updated")

    run(scenario())


def test_an_event_that_comes_twice_is_handled_once() -> None:
    async def scenario() -> None:
        async with world() as w:
            await w.handle("evt_1", "invoice.paid")
            reads_after_first = w.stripe.subscription_reads

            was_duplicate = await w.handle("evt_1", "invoice.paid")

            assert was_duplicate
            assert w.stripe.subscription_reads == reads_after_first

    run(scenario())


def test_a_later_event_brings_the_mirror_up_to_date() -> None:
    async def scenario() -> None:
        async with world() as w:
            await w.handle("evt_1", "customer.subscription.updated")
            w.stripe.subscription = StripeSubscriptionSnapshot(
                subscription_id=SUBSCRIPTION_ID,
                customer_id=CUSTOMER_ID,
                status=SubscriptionStatus.PAST_DUE,
                price_lookup_key="hosted_yearly",
                current_period_end=PERIOD_END.add_minutes(60),
                cancel_at_period_end=True,
                metadata={},
            )
            w.stripe.customer = StripeCustomerSnapshot(
                customer_id=CUSTOMER_ID,
                email="ada@new.example.com",
                name=None,
                metadata={},
            )

            await w.handle("evt_2", "customer.subscription.updated")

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

            await w.handle("evt_1", "checkout.session.completed")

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
                price_lookup_key="made_by_hand",
                current_period_end=PERIOD_END,
                cancel_at_period_end=False,
                metadata={},
            )

            was_duplicate = await w.handle("evt_1", "invoice.paid")

            assert not was_duplicate
            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is None
            assert (await w.customers.find_by_stripe_customer_id(CUSTOMER_ID)) is None
            assert (
                await w.events.find_by_stripe_event_id(StripeEventId("evt_1"))
            ) is not None

    run(scenario())


def test_the_name_a_license_is_for_comes_from_the_subscription() -> None:
    async def scenario() -> None:
        async with world() as w:
            w.stripe.subscription = StripeSubscriptionSnapshot(
                subscription_id=SUBSCRIPTION_ID,
                customer_id=CUSTOMER_ID,
                status=SubscriptionStatus.ACTIVE,
                price_lookup_key="selfhosted_yearly",
                current_period_end=PERIOD_END,
                cancel_at_period_end=False,
                metadata={"licensee_name": "The Smiths"},
            )

            await w.handle("evt_1", "checkout.session.completed")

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
            was_duplicate = await w.handle(
                "evt_1", "charge.refunded", subscription_id=None
            )

            assert not was_duplicate
            assert w.stripe.subscription_reads == 0
            assert (
                await w.events.find_by_stripe_event_id(StripeEventId("evt_1"))
            ) is not None

    run(scenario())


def test_an_event_of_a_type_commerce_does_not_act_on_is_only_noted() -> None:
    async def scenario() -> None:
        async with world() as w:
            await w.handle("evt_1", "customer.created")

            assert w.stripe.subscription_reads == 0
            assert (
                await w.events.find_by_stripe_event_id(StripeEventId("evt_1"))
            ) is not None

    run(scenario())


def test_an_event_is_not_noted_as_handled_when_stripe_fails() -> None:
    async def scenario() -> None:
        async with world() as w:
            w.stripe.fail = True

            with pytest.raises(RuntimeError, match="Stripe is down"):
                await w.handle("evt_1", "invoice.paid")

            assert (
                await w.events.find_by_stripe_event_id(StripeEventId("evt_1"))
            ) is None

            # And the next delivery goes through.
            w.stripe.fail = False
            assert not await w.handle("evt_1", "invoice.paid")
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
