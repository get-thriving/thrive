"""Tests for receiving what Stripe pushes to the webhook.

The mirror tests run against real repositories over an in-memory SQLite
database, with a fake Stripe to answer what the mirror asks.
"""

import asyncio
import dataclasses
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, cast

import jupiter.core
import pytest
from jupiter.core.commerce.domain import (
    THE_COMMERCE_DOMAIN_REF_ID,
    CommerceDomain,
    CommerceDomainRepository,
)
from jupiter.core.commerce.impl.sqlite_repository import (
    SqliteCommerceDomainRepository,
    SqliteCustomerRepository,
    SqliteIssuedLicenseRepository,
    SqliteStripeEventRepository,
    SqliteSubscriptionRepository,
)
from jupiter.core.commerce.service.revoke_issued_licenses import (
    RevokeIssuedLicensesService,
)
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
from jupiter.core.commerce.testing.commerce_world import (
    NOW,
    SIGNING_KEY,
    CommerceWorld,
    context_at,
    days,
    invoice,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.stripe_events import (
    CUSTOMER_ID,
    EVENTS,
    ORIGIN,
    OTHER_ORIGIN,
    SUBSCRIPTION_ID,
    event_body,
    real_client,
    sign,
    signed_event_of_type,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.config import JupiterGuestMutationContext
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.impl.sqlite_repository import (
    SqliteLicenseDomainRepository,
    SqliteLicenseRepository,
)
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.realm.realm import EventStoreRealm
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from pydantic_core import to_jsonable_python
from sqlalchemy import MetaData, insert, text
from sqlalchemy.ext.asyncio import create_async_engine

PERIOD_END = Timestamp.from_unix_timestamp(1_802_592_000)


class _MirrorStripe(StripeClient):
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


@dataclass
class _MirrorWorld:
    """A database with the repositories commerce needs, and a fake Stripe."""

    uow: DomainUnitOfWork
    customers: SqliteCustomerRepository
    subscriptions: SqliteSubscriptionRepository
    issued_licenses: SqliteIssuedLicenseRepository
    events: SqliteStripeEventRepository
    stripe: _MirrorStripe = field(default_factory=_MirrorStripe)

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
                domain_storage_engine=_MirrorEngine(self.uow),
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


class _MirrorEngine:
    """Hands out the one unit of work of the test."""

    def __init__(self, uow: DomainUnitOfWork) -> None:
        self._uow = uow

    @asynccontextmanager
    async def get_unit_of_work(self) -> AsyncIterator[DomainUnitOfWork]:
        yield self._uow


@asynccontextmanager
async def _mirror_world() -> AsyncIterator[_MirrorWorld]:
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
        # What keeps two deliveries of an event from both being noted, as the
        # migration makes it.
        await connection.execute(
            text(
                "CREATE UNIQUE INDEX ix_commerce_stripe_event_stripe_event_id "
                "ON commerce_stripe_event (stripe_event_id)"
            )
        )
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
        yield _MirrorWorld(uow, customers, subscriptions, issued, events)
    await engine.dispose()


def _run_mirror(coro: Any) -> Any:
    return asyncio.run(coro)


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


def test_the_first_event_of_a_subscription_makes_the_mirror() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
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

    _run_mirror(scenario())


def test_a_delivery_with_a_bad_signature_is_refused_and_changes_nothing() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
            with pytest.raises(InputValidationError, match="not signed"):
                await w.receive("invoice_paid", signature="t=1,v1=nope")

            assert w.stripe.subscription_reads == 0
            assert (
                await w.events.find_by_stripe_event_id(
                    StripeEventId("evt_1TestInvoicePaid")
                )
            ) is None

    _run_mirror(scenario())


def test_the_use_case_refuses_a_delivery_with_no_signature() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
            with pytest.raises(InputValidationError, match="not signed"):
                await w.receive("invoice_paid", signature=None)

            assert w.stripe.subscription_reads == 0

    _run_mirror(scenario())


def test_an_event_of_a_type_commerce_does_not_act_on_is_ignored() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
            outcome = await w.receive(
                "", body=signed_event_of_type("customer.created"), signature="signed"
            )

            assert outcome == StripeWebhookOutcome.IGNORED
            assert w.stripe.subscription_reads == 0
            assert (
                await w.events.find_by_stripe_event_id(StripeEventId("evt_1TestOther"))
            ) is None

    _run_mirror(scenario())


def test_an_event_that_comes_twice_is_handled_once() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
            await w.receive("invoice_paid")
            reads_after_first = w.stripe.subscription_reads

            outcome = await w.receive("invoice_paid")

            assert outcome == StripeWebhookOutcome.DUPLICATE
            assert w.stripe.subscription_reads == reads_after_first

    _run_mirror(scenario())


def test_a_later_event_brings_the_mirror_up_to_date() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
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

    _run_mirror(scenario())


def test_a_customer_that_is_a_user_keeps_the_user() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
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

    _run_mirror(scenario())


def test_a_subscription_of_a_price_we_do_not_sell_is_left_alone() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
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

    _run_mirror(scenario())


def test_a_subscription_stamped_by_another_deployment_is_left_alone() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
            w.stripe.subscription = dataclasses.replace(
                w.stripe.subscription, origin=OTHER_ORIGIN
            )

            outcome = await w.receive("invoice_paid")

            assert outcome == StripeWebhookOutcome.HANDLED
            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is None
            assert (await w.customers.find_by_stripe_customer_id(CUSTOMER_ID)) is None

    _run_mirror(scenario())


def test_a_customer_stamped_by_another_deployment_is_left_alone() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
            w.stripe.customer = dataclasses.replace(
                w.stripe.customer, origin=OTHER_ORIGIN
            )

            await w.receive("invoice_paid")

            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is None
            assert (await w.customers.find_by_stripe_customer_id(CUSTOMER_ID)) is None

    _run_mirror(scenario())


@pytest.mark.parametrize("origin", [ORIGIN, None])
def test_what_this_deployment_stamped_or_nobody_did_is_taken(
    origin: StripeOrigin | None,
) -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
            w.stripe.subscription = dataclasses.replace(
                w.stripe.subscription, origin=origin
            )
            w.stripe.customer = dataclasses.replace(w.stripe.customer, origin=origin)

            await w.receive("invoice_paid")

            assert (
                await w.subscriptions.find_by_stripe_subscription_id(SUBSCRIPTION_ID)
            ) is not None

    _run_mirror(scenario())


def test_the_name_a_license_is_for_comes_from_the_subscription() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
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

    _run_mirror(scenario())


def test_an_event_that_names_no_subscription_is_only_noted() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
            outcome = await w.receive("charge_refunded")

            assert outcome == StripeWebhookOutcome.HANDLED
            assert w.stripe.subscription_reads == 0
            assert (
                await w.events.find_by_stripe_event_id(
                    StripeEventId("evt_1TestChargeRefunded")
                )
            ) is not None

    _run_mirror(scenario())


def test_an_event_is_not_noted_as_handled_when_stripe_fails() -> None:
    async def scenario() -> None:
        async with _mirror_world() as w:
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

    _run_mirror(scenario())


async def _receive(w: CommerceWorld, name: str) -> None:
    payload = (EVENTS / f"{name}.json").read_bytes()
    use_case = object.__new__(ReceiveStripeWebhookUseCase)
    use_case._ports = cast(  # type: ignore[misc]
        Any,
        SimpleNamespace(
            domain_storage_engine=w.engine,
            stripe_client=w.stripe,
            email_sender=w.email,
        ),
    )
    use_case._global_properties = cast(  # type: ignore[misc]
        Any, SimpleNamespace(license_signing_key=SIGNING_KEY)
    )
    await use_case._execute(
        NoOpProgressReporter(),
        JupiterGuestMutationContext(auth_token=None, domain_context=context_at(NOW)),
        ReceiveStripeWebhookArgs(
            payload=StripeWebhookPayload(payload.decode()),
            signature=StripeSignatureHeader(sign(payload)),
        ),
    )


def test_a_paid_invoice_event_issues_the_license_of_a_hosted_user() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        customer = await w.customer(user, stripe_id=str(CUSTOMER_ID))
        await w.subscription(customer)
        w.stripe.invoices = [invoice(7, -1, 29)]

        await _receive(w, "invoice_paid")

        installed = await w.installed_for(user)
        assert len(installed) == 1
        assert installed[0].ends_at == days(29)

    run_in_commerce_world(scenario)


def test_a_fully_refunded_charge_revokes_the_license_of_its_invoice() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        w.stripe.refunded[StripeChargeId("ch_3TestCharge")] = StripeInvoiceId("in_1")

        await _receive(w, "charge_refunded")

        issued = (await w.all_issued())[0]
        assert issued.is_revoked
        assert (await w.installed_for(user))[0].status == LicenseStatus.REVOKED

    run_in_commerce_world(scenario)


def test_a_refund_delivered_again_changes_nothing_more() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        w.stripe.refunded[StripeChargeId("ch_3TestCharge")] = StripeInvoiceId("in_1")
        await _receive(w, "charge_refunded")
        first = await w.all_issued()

        # Not the same event, which would be noted as handled, but the same refund.
        await RevokeIssuedLicensesService(cast(Any, w.engine)).do_it(
            context_at(days(1)), StripeInvoiceId("in_1")
        )

        again = await w.all_issued()
        assert again[0].revoked_at == first[0].revoked_at
        assert again[0].version == first[0].version

    run_in_commerce_world(scenario)


def test_a_refund_that_is_not_in_full_revokes_nothing() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        # Stripe says no invoice was fully refunded: the fake knows of none.

        await _receive(w, "charge_refunded")

        assert not (await w.all_issued())[0].is_revoked
        assert (await w.installed_for(user))[0].status == LicenseStatus.ACTIVE

    run_in_commerce_world(scenario)


def test_a_license_that_was_revoked_is_not_issued_again_by_a_later_reconcile() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        w.stripe.refunded[StripeChargeId("ch_3TestCharge")] = StripeInvoiceId("in_1")
        await _receive(w, "charge_refunded")

        issued = await w.reconcile(subscription, at=days(1))

        assert issued == []
        assert len(await w.all_issued()) == 1

    run_in_commerce_world(scenario)


def test_an_event_another_delivery_noted_meanwhile_is_a_duplicate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Two deliveries raced, and the other one won."""

    async def scenario() -> None:
        async with _mirror_world() as w:
            await w.receive("invoice_paid")

            async def not_seen(self: object, event_id: object) -> None:
                return None

            monkeypatch.setattr(
                SqliteStripeEventRepository, "find_by_stripe_event_id", not_seen
            )

            assert await w.receive("invoice_paid") == StripeWebhookOutcome.DUPLICATE

    _run_mirror(scenario())
