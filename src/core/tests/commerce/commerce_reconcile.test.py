"""Tests for what commerce does once it knows what was paid: licenses, sessions, closing.

Everything runs against real repositories over an in-memory SQLite database,
with a fake Stripe that answers what commerce asks: the invoices that were paid,
the charges that were refunded, and who is subscribed.
"""

import asyncio
import hashlib
import hmac
import json
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any, TypeVar, cast

import jupiter.core
import pytest
from jupiter.core.auth.sub.email_verification.email_sender import EmailSender
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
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
from jupiter.core.commerce.impl.stripe_stripe_client import StripeStripeClient
from jupiter.core.commerce.service.cancel_user_subscriptions import (
    CancelUserSubscriptionsService,
)
from jupiter.core.commerce.service.reconcile_subscription import (
    ReconcileSubscriptionService,
)
from jupiter.core.commerce.service.revoke_issued_licenses import (
    RevokeIssuedLicensesService,
)
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.checkout_destination import (
    CheckoutDestination,
)
from jupiter.core.commerce.sub.customer.root import Customer, CustomerRepository
from jupiter.core.commerce.sub.customer.self_hosted_checkout_state import (
    SelfHostedCheckoutState,
)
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
from jupiter.core.commerce.sub.customer.use_case.create_checkout_session import (
    CreateCheckoutSessionArgs,
    CreateCheckoutSessionUseCase,
)
from jupiter.core.commerce.sub.customer.use_case.create_portal_session import (
    CreatePortalSessionArgs,
    CreatePortalSessionUseCase,
)
from jupiter.core.commerce.sub.customer.use_case.load_billing import (
    LoadBillingArgs,
    LoadBillingUseCase,
)
from jupiter.core.commerce.sub.customer.use_case.load_self_hosted_checkout_result import (
    LoadSelfHostedCheckoutResultArgs,
    LoadSelfHostedCheckoutResultUseCase,
)
from jupiter.core.commerce.sub.customer.use_case.load_self_hosted_portal import (
    LoadSelfHostedPortalArgs,
    LoadSelfHostedPortalUseCase,
)
from jupiter.core.commerce.sub.customer.use_case.start_self_hosted_checkout import (
    StartSelfHostedCheckoutArgs,
    StartSelfHostedCheckoutUseCase,
)
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseNotFoundError,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.issued_license.stripe_invoice_snapshot import (
    StripeInvoiceSnapshot,
)
from jupiter.core.commerce.sub.issued_license.use_case.create_invoice_page import (
    CreateInvoicePageArgs,
    CreateInvoicePageUseCase,
)
from jupiter.core.commerce.sub.issued_license.use_case.email_my_license import (
    COOLDOWN_MINUTES,
    EmailMyLicenseArgs,
    EmailMyLicenseUseCase,
)
from jupiter.core.commerce.sub.issued_license.use_case.load_invoice import (
    InvoiceLoadArgs,
    InvoiceLoadUseCase,
)
from jupiter.core.commerce.sub.stripe_event.root import (
    StripeEvent,
    StripeEventRepository,
)
from jupiter.core.commerce.sub.stripe_event.stripe_charge_id import StripeChargeId
from jupiter.core.commerce.sub.stripe_event.stripe_signature_header import (
    StripeSignatureHeader,
)
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_event import (
    StripeWebhookEvent,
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
    SubscriptionNotFoundError,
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
from jupiter.core.commerce.sub.subscription.use_case.load import (
    SubscriptionLoadArgs,
    SubscriptionLoadUseCase,
)
from jupiter.core.commerce.sub.subscription.use_case.sync import (
    SyncSubscriptionsArgs,
    SyncSubscriptionsUseCase,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.config import (
    JupiterBackgroundMutationContext,
    JupiterGuestMutationContext,
    JupiterLoggedInMutationContext,
)
from jupiter.core.env import Env
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.instance import Instance
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.impl.sqlite_repository import (
    SqliteLicenseDomainRepository,
    SqliteLicenseRepository,
)
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.core.universe import Universe
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from pydantic_core import to_jsonable_python
from sqlalchemy import MetaData, insert
from sqlalchemy.ext.asyncio import create_async_engine

NOW = Timestamp.from_unix_timestamp(1_800_000_000)
# Where this deployment is, and another one that shares its Stripe account.
ORIGIN = StripeOrigin(
    instance=Instance("main"), env=Env.LOCAL, universe=Universe("dev")
)
OTHER_ORIGIN = StripeOrigin(
    instance=Instance("elsewhere"), env=Env.LOCAL, universe=Universe("dev")
)
EVENTS = Path(__file__).parent / "events"
WEBHOOK_SECRET = "whsec_a_secret_for_the_tests"  # nosec B105
KEY = LicenseSigningKey(
    kid=LicenseKid("dev-1"), private_key=LicensePrivateKey.generate()
)

SUBSCRIPTION_ID = StripeSubscriptionId("sub_1TestHostedMonthly")
CUSTOMER_ID = StripeCustomerId("cus_TestHosted")
_T = TypeVar("_T")


def days(days: float, from_time: Timestamp = NOW) -> Timestamp:
    """The time this many days from the given time, which can be negative."""
    return from_time.add_minutes(int(days * 24 * 60))


def context_at(at: Timestamp) -> DomainContext:
    return DomainContext(
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        event_source="test",
        action_timestamp=at,
        _context_str="test",
    )


def invoice(
    number: int,
    start_days: float,
    end_days: float,
    *,
    subscription: str | None = None,
    origin: StripeOrigin | None = None,
) -> StripeInvoiceSnapshot:
    """A paid invoice, for a period counted in days from the test's now."""
    return StripeInvoiceSnapshot(
        invoice_id=StripeInvoiceId(f"in_{number}"),
        subscription_id=StripeSubscriptionId(subscription or str(SUBSCRIPTION_ID)),
        period_start=days(start_days),
        period_end=days(end_days),
        origin=origin,
    )


class _FakeStripe(StripeClient):
    """Answers what commerce asks, and notes what it was asked to do."""

    @property
    def origin(self) -> StripeOrigin:
        return ORIGIN

    def __init__(self) -> None:
        self.portal_url: URL | None = URL("https://billing.stripe.test/login")
        self.self_hosted_checkouts: list[tuple[str, str, str]] = []
        self.sessions: dict[StripeCheckoutSessionId, StripeCheckoutSessionSnapshot] = {}
        self.invoices: list[StripeInvoiceSnapshot] = []
        self.refunded: dict[StripeChargeId, StripeInvoiceId] = {}
        self.open_subscription_ids: list[StripeSubscriptionId] = []
        self.subscriptions: dict[StripeSubscriptionId, StripeSubscriptionSnapshot] = {}
        self.customers: dict[StripeCustomerId, StripeCustomerSnapshot] = {}
        self.stamped_customers: list[StripeCustomerId] = []
        self.stamped_subscriptions: list[StripeSubscriptionId] = []
        self.stamped_invoices: list[StripeInvoiceId] = []
        self.stamp_fails = False
        self.fail_for: set[StripeSubscriptionId] = set()
        self.created_customers: list[tuple[str, str, EntityId]] = []
        self.checkouts: list[dict[str, Any]] = []
        self.portals: list[tuple[StripeCustomerId, str]] = []
        self.canceled: list[StripeSubscriptionId] = []
        self.previous_session_id: StripeCheckoutSessionId | None = None
        self.checkout_in_progress = False
        # What was asked in the course of a checkout, in the order it was asked.
        self.calls: list[str] = []
        self.invoices_without_a_page: set[StripeInvoiceId] = set()
        self.asked_of_stripe = 0

    @property
    def portal_login_url(self) -> URL | None:
        return self.portal_url

    async def create_self_hosted_checkout_session(
        self,
        licensee_name: LicenseeName,
        success_url: SystemUrl,
        cancel_url: SystemUrl,
    ) -> URL:
        self.self_hosted_checkouts.append(
            (str(licensee_name), str(success_url), str(cancel_url))
        )
        return URL("https://checkout.stripe.test/self-hosted")

    async def retrieve_checkout_session(
        self, session_id: StripeCheckoutSessionId
    ) -> StripeCheckoutSessionSnapshot | None:
        return self.sessions.get(session_id)

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
        return StripeStripeClient(
            api_key="sk_test_unused",
            webhook_secret=WEBHOOK_SECRET,
            origin=ORIGIN,
            managed_payments=False,
            portal_login_url=None,
        ).construct_event(payload, signature_header)

    async def retrieve_subscription(
        self, subscription_id: StripeSubscriptionId
    ) -> StripeSubscriptionSnapshot:
        self.asked_of_stripe += 1
        if subscription_id in self.fail_for:
            raise RuntimeError("Stripe is down")
        return self.subscriptions[subscription_id]

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        return self.customers[customer_id]

    async def list_open_subscription_ids(
        self, customer_id: StripeCustomerId | None = None
    ) -> list[StripeSubscriptionId]:
        self.asked_of_stripe += 1
        self.calls.append("list_subscriptions")
        if customer_id is None:
            return list(self.open_subscription_ids)
        return [
            subscription_id
            for subscription_id in self.open_subscription_ids
            if self.subscriptions[subscription_id].customer_id == customer_id
        ]

    async def list_paid_invoices(
        self, subscription_id: StripeSubscriptionId
    ) -> list[StripeInvoiceSnapshot]:
        self.asked_of_stripe += 1
        return [i for i in self.invoices if i.subscription_id == subscription_id]

    async def find_fully_refunded_invoice(
        self, charge_id: StripeChargeId
    ) -> StripeInvoiceId | None:
        return self.refunded.get(charge_id)

    async def retrieve_invoice_page_url(
        self, invoice_id: StripeInvoiceId
    ) -> URL | None:
        self.asked_of_stripe += 1
        if invoice_id in self.invoices_without_a_page:
            return None
        return URL(f"https://invoice.stripe.test/i/{invoice_id}")

    async def create_customer(
        self,
        email: EmailAddress,
        name: str,
        user_ref_id: EntityId,
        test_clock_id: str | None = None,
    ) -> StripeCustomerId:
        self.created_customers.append((str(email), name, user_ref_id))
        return StripeCustomerId(f"cus_Made{len(self.created_customers)}")

    async def expire_open_checkout_sessions(
        self, customer_id: StripeCustomerId
    ) -> StripeCheckoutSessionId | None:
        self.calls.append("expire_checkouts")
        return self.previous_session_id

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
        self.calls.append("create_checkout")
        if self.checkout_in_progress:
            raise StripeClient.CheckoutInProgressError("key in use")
        self.checkouts.append(
            {
                "customer_id": customer_id,
                "price_lookup_key": price_lookup_key,
                "customer_ref_id": customer_ref_id,
                "licensee_name": licensee_name,
                "success_url": str(success_url),
                "cancel_url": str(cancel_url),
                "previous_session_id": previous_session_id,
            }
        )
        return URL("https://checkout.stripe.test/session")

    async def create_portal_session(
        self, customer_id: StripeCustomerId, return_url: SystemUrl
    ) -> URL:
        self.portals.append((customer_id, str(return_url)))
        return URL("https://billing.stripe.test/session")

    async def stamp_customer(self, customer_id: StripeCustomerId) -> None:
        if self.stamp_fails:
            raise RuntimeError("Stripe is down")
        self.stamped_customers.append(customer_id)

    async def stamp_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        if self.stamp_fails:
            raise RuntimeError("Stripe is down")
        self.stamped_subscriptions.append(subscription_id)

    async def stamp_invoice(self, invoice_id: StripeInvoiceId) -> None:
        if self.stamp_fails:
            raise RuntimeError("Stripe is down")
        self.stamped_invoices.append(invoice_id)

    async def cancel_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        # What Stripe does with one that is already over: nothing, and no error.
        if subscription_id not in self.canceled:
            self.canceled.append(subscription_id)


@dataclass
class SentMessage:
    """A message the fake email sender was asked to send."""

    to: str
    subject: str
    html: str
    attachments: list[EmailAttachment]


class _FakeEmailSender(EmailSender):
    """Notes what it was asked to send, and can be made to fail."""

    def __init__(self) -> None:
        self.sent: list[SentMessage] = []
        self.failing = False

    async def send_email(
        self, email_address: EmailAddress, verification_code: VerificationCodePlain
    ) -> None:
        raise NotImplementedError

    async def send_message(
        self,
        email_address: EmailAddress,
        subject: str,
        html_body: str,
        attachments: list[EmailAttachment],
    ) -> None:
        if self.failing:
            raise RuntimeError("The email service is down")
        self.sent.append(
            SentMessage(str(email_address), subject, html_body, attachments)
        )


class _Engine:
    """Hands out the one unit of work of the test."""

    def __init__(self, uow: DomainUnitOfWork) -> None:
        self._uow = uow

    @asynccontextmanager
    async def get_unit_of_work(self) -> AsyncIterator[DomainUnitOfWork]:
        yield self._uow


@dataclass
class World:
    """A database with what commerce and licensing keep, and a fake Stripe."""

    uow: DomainUnitOfWork
    users: SqliteUserRepository
    license_domains: SqliteLicenseDomainRepository
    licenses: SqliteLicenseRepository
    customers: SqliteCustomerRepository
    subscriptions: SqliteSubscriptionRepository
    issued: SqliteIssuedLicenseRepository
    stripe: _FakeStripe = field(default_factory=_FakeStripe)
    email: _FakeEmailSender = field(default_factory=_FakeEmailSender)
    _serial: int = 0

    @property
    def engine(self) -> _Engine:
        return _Engine(self.uow)

    def reconciler(self, key: LicenseSigningKey | None = KEY) -> Any:
        return ReconcileSubscriptionService(cast(Any, self.engine), self.stripe, key)

    async def user(self) -> User:
        """A user, with a license domain."""
        self._serial += 1
        ctx = context_at(days(-100))
        user = await self.users.create(
            User.new_standard_user_local(
                ctx=ctx,
                role=UserRole.STANDARD,
                email_address=EmailAddress(f"user{self._serial}@example.com"),
                name=UserName("Ada Lovelace"),
                feature_flag_controls=UserFeatureFlagsControls(controls={}),
                feature_flags={},
                verified=True,
            )
        )
        await self.license_domains.create(
            LicenseDomain.new_license_domain(ctx=ctx, user_ref_id=user.ref_id)
        )
        return user

    async def customer(
        self, user: User | None, stripe_id: str | None = None
    ) -> Customer:
        """A customer, who is the user if there is one."""
        self._serial += 1
        return await self.customers.create(
            Customer.new_customer(
                context_at(days(-50)),
                commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                stripe_customer_id=StripeCustomerId(
                    stripe_id or f"cus_Test{self._serial}"
                ),
                user_ref_id=None if user is None else user.ref_id,
                email=EmailAddress("ada@example.com"),
                stripe_name="Ada Lovelace",
            )
        )

    async def subscription(
        self,
        customer: Customer,
        key: PriceLookupKey = PriceLookupKey.HOSTED_MONTHLY,
        *,
        stripe_id: StripeSubscriptionId = SUBSCRIPTION_ID,
        status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
        licensee: str | None = None,
    ) -> Subscription:
        """The mirror of a subscription, and what Stripe says of it."""
        self.stripe.subscriptions[stripe_id] = StripeSubscriptionSnapshot(
            subscription_id=stripe_id,
            customer_id=customer.stripe_customer_id,
            status=status,
            price_lookup_key=key,
            current_period_end=days(30),
            cancel_at_period_end=False,
            licensee_name=None if licensee is None else LicenseeName(licensee),
            origin=None,
        )
        self.stripe.customers[customer.stripe_customer_id] = StripeCustomerSnapshot(
            customer_id=customer.stripe_customer_id,
            email=customer.email,
            name="Ada Lovelace",
            origin=None,
        )
        return await self.subscriptions.create(
            Subscription.new_subscription(
                context_at(days(-50)),
                commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                customer_ref_id=customer.ref_id,
                stripe_subscription_id=stripe_id,
                channel=key.channel,
                price_lookup_key=key,
                status=status,
                current_period_end=days(30),
                cancel_at_period_end=False,
                licensee_name=None if licensee is None else LicenseeName(licensee),
            )
        )

    async def reconcile(
        self, subscription: Subscription, at: Timestamp = NOW
    ) -> list[IssuedLicense]:
        return cast(
            list[IssuedLicense],
            await self.reconciler().do_it(context_at(at), subscription),
        )

    async def installed_for(self, user: User) -> list[License]:
        domain = await self.license_domains.load_by_parent(user.ref_id)
        return await self.licenses.find_all_for_holder(
            LicenseHolderKind.USER, domain.ref_id
        )

    async def all_issued(self) -> list[IssuedLicense]:
        return await self.issued.find_all(parent_ref_id=THE_COMMERCE_DOMAIN_REF_ID)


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
        yield World(
            uow, users, license_domains, licenses, customers, subscriptions, issued
        )
    await engine.dispose()


def _run(scenario: Callable[[World], Awaitable[_T]]) -> _T:
    async def go() -> _T:
        async with world() as the_world:
            return await scenario(the_world)

    return asyncio.run(go())


# Issuing


def test_a_paid_invoice_issues_a_license_and_installs_it_for_a_hosted_user() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]

        issued = await w.reconcile(subscription)

        assert len(issued) == 1
        assert issued[0].channel == LicenseChannel.HOSTED
        assert issued[0].starts_at == days(0)
        assert issued[0].ends_at == days(30)
        assert issued[0].subscription_ref_id == subscription.ref_id
        assert issued[0].stripe_invoice_id == StripeInvoiceId("in_1")
        installed = await w.installed_for(user)
        assert len(installed) == 1
        assert installed[0].jti == issued[0].jti
        assert installed[0].source == LicenseSource.STRIPE
        assert installed[0].holder_kind == LicenseHolderKind.USER
        assert installed[0].channel == LicenseChannel.HOSTED
        assert installed[0].seats.the_seats == 1
        assert installed[0].grace_days.the_days == 15
        assert installed[0].starts_at == days(0)
        assert installed[0].ends_at == days(30)
        assert installed[0].status == LicenseStatus.ACTIVE
        assert installed[0].kid == KEY.kid
        assert installed[0].token == issued[0].token
        assert str(installed[0].licensee_email) == "ada@example.com"

    _run(scenario)


def test_the_license_is_made_out_to_the_name_on_the_subscription() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(
            await w.customer(user), licensee="Ada's Studio"
        )
        w.stripe.invoices = [invoice(1, 0, 30)]

        await w.reconcile(subscription)

        assert str((await w.installed_for(user))[0].licensee_name) == "Ada's Studio"

    _run(scenario)


def test_the_license_it_issued_is_signed_so_that_it_verifies() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]

        issued = (await w.reconcile(subscription))[0]

        verified = VerifiedLicense.from_license_text(
            issued.token, {KEY.kid: KEY.private_key.public_key()}
        )
        assert verified.claims.jti == issued.jti
        assert verified.claims.holder_user_ref_id == user.ref_id
        assert verified.claims.seats.the_seats == 1

    _run(scenario)


def test_reconciling_again_issues_nothing_twice() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)

        issued_again = await w.reconcile(subscription)

        assert issued_again == []
        assert len(await w.all_issued()) == 1
        assert len(await w.installed_for(user)) == 1

    _run(scenario)


def test_a_renewal_that_has_not_started_waits_and_takes_nothing_away() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, -20, 10)]
        await w.reconcile(subscription)

        # The renewal is paid some days before the current period runs out.
        w.stripe.invoices = [invoice(1, -20, 10), invoice(2, 10, 40)]
        await w.reconcile(subscription)

        installed = {str(i.stripe_invoice_id): i for i in await w.all_issued()}
        by_jti = {str(lic.jti): lic for lic in await w.installed_for(user)}
        assert len(by_jti) == 2
        assert by_jti[str(installed["in_1"].jti)].status == LicenseStatus.ACTIVE
        assert by_jti[str(installed["in_2"].jti)].status == LicenseStatus.ACTIVE

    _run(scenario)


def test_a_license_that_has_started_supersedes_the_ones_it_covers() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        # The first period ended a day ago, and is in its grace. The renewal has
        # started, and is the one that counts.
        w.stripe.invoices = [invoice(1, -20, -1), invoice(2, -1, 29)]

        await w.reconcile(subscription)

        issued = {str(i.stripe_invoice_id): i for i in await w.all_issued()}
        by_jti = {str(lic.jti): lic for lic in await w.installed_for(user)}
        assert by_jti[str(issued["in_1"].jti)].status == LicenseStatus.SUPERSEDED
        assert by_jti[str(issued["in_2"].jti)].status == LicenseStatus.ACTIVE

    _run(scenario)


def test_a_plan_change_issues_a_license_that_supersedes_the_current_one() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        customer = await w.customer(user)
        monthly = await w.subscription(customer, PriceLookupKey.HOSTED_MONTHLY)
        w.stripe.invoices = [invoice(1, -10, 20)]
        await w.reconcile(monthly)

        # Monthly to yearly pays for a year, starting now.
        yearly = monthly.refresh(
            context_at(NOW),
            channel=LicenseChannel.HOSTED,
            price_lookup_key=PriceLookupKey.HOSTED_YEARLY,
            status=SubscriptionStatus.ACTIVE,
            current_period_end=days(365),
            cancel_at_period_end=False,
            licensee_name=None,
        )
        yearly = await w.subscriptions.save(yearly)
        w.stripe.invoices = [invoice(1, -10, 20), invoice(2, 0, 365)]
        await w.reconcile(yearly)

        issued = {str(i.stripe_invoice_id): i for i in await w.all_issued()}
        by_jti = {str(lic.jti): lic for lic in await w.installed_for(user)}
        assert by_jti[str(issued["in_1"].jti)].status == LicenseStatus.SUPERSEDED
        assert by_jti[str(issued["in_2"].jti)].status == LicenseStatus.ACTIVE
        assert by_jti[str(issued["in_2"].jti)].ends_at == days(365)

    _run(scenario)


@pytest.mark.parametrize(
    "status",
    [SubscriptionStatus.PAST_DUE, SubscriptionStatus.CANCELED],
)
def test_a_subscription_that_is_not_paying_has_nothing_new(
    status: SubscriptionStatus,
) -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user), status=status)
        w.stripe.invoices = [invoice(1, -20, 10)]
        await w.reconcile(subscription)

        # Nothing was paid since: the status alone issues nothing.
        issued = await w.reconcile(subscription, at=days(15))

        assert issued == []
        installed = await w.installed_for(user)
        assert len(installed) == 1
        assert installed[0].status == LicenseStatus.ACTIVE
        # The license is in grace, which is what runs out the old one.
        assert installed[0].grace_ends_at == days(25)

    _run(scenario)


def test_an_invoice_whose_period_and_grace_are_over_issues_nothing() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        # Ended 40 days ago, and hosted grace is 15.
        w.stripe.invoices = [invoice(1, -70, -40)]

        issued = await w.reconcile(subscription)

        assert issued == []
        assert await w.installed_for(user) == []

    _run(scenario)


def test_a_self_hosted_subscription_is_issued_a_license_and_nothing_is_installed() -> (
    None
):
    async def scenario(w: World) -> None:
        customer = await w.customer(None)
        subscription = await w.subscription(
            customer, PriceLookupKey.SELFHOSTED_YEARLY, licensee="The Smiths"
        )
        w.stripe.invoices = [invoice(1, 0, 365)]

        issued = await w.reconcile(subscription)

        assert len(issued) == 1
        assert issued[0].channel == LicenseChannel.SELF_HOSTED
        assert issued[0].seats.the_seats == 5
        verified = VerifiedLicense.from_license_text(
            issued[0].token, {KEY.kid: KEY.private_key.public_key()}
        )
        assert verified.claims.holder_kind == LicenseHolderKind.INSTANCE
        assert verified.claims.holder_user_ref_id is None
        assert verified.claims.grace_days.the_days == 30
        assert str(verified.claims.licensee_name) == "The Smiths"
        # Hosted installs it for the user: a self-hosted license is a file.
        assert await w.licenses.find_all_for_holder(LicenseHolderKind.INSTANCE) == []

    _run(scenario)


def test_a_hosted_subscription_of_a_customer_who_is_no_user_is_issued_nothing() -> None:
    async def scenario(w: World) -> None:
        subscription = await w.subscription(await w.customer(None))
        w.stripe.invoices = [invoice(1, 0, 30)]

        assert await w.reconcile(subscription) == []
        assert await w.all_issued() == []

    _run(scenario)


def test_nothing_is_issued_without_a_signing_key() -> None:
    async def scenario(w: World) -> None:
        subscription = await w.subscription(await w.customer(await w.user()))
        w.stripe.invoices = [invoice(1, 0, 30)]

        with pytest.raises(RuntimeError, match="LICENSE_SIGNING"):
            await w.reconciler(None).do_it(context_at(NOW), subscription)

    _run(scenario)


# The webhook, end to end


def _sign(payload: bytes) -> str:
    signed_at = int(time.time())
    digest = hmac.new(
        WEBHOOK_SECRET.encode(), f"{signed_at}.".encode() + payload, hashlib.sha256
    ).hexdigest()
    return f"t={signed_at},v1={digest}"


async def _receive(w: World, name: str) -> None:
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
        Any, SimpleNamespace(license_signing_key=KEY)
    )
    await use_case._execute(
        NoOpProgressReporter(),
        JupiterGuestMutationContext(auth_token=None, domain_context=context_at(NOW)),
        ReceiveStripeWebhookArgs(
            payload=StripeWebhookPayload(payload.decode()),
            signature=StripeSignatureHeader(_sign(payload)),
        ),
    )


def test_a_paid_invoice_event_issues_the_license_of_a_hosted_user() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        customer = await w.customer(user, stripe_id=str(CUSTOMER_ID))
        await w.subscription(customer)
        w.stripe.invoices = [invoice(7, -1, 29)]

        await _receive(w, "invoice_paid")

        installed = await w.installed_for(user)
        assert len(installed) == 1
        assert installed[0].ends_at == days(29)

    _run(scenario)


def test_a_fully_refunded_charge_revokes_the_license_of_its_invoice() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        w.stripe.refunded[StripeChargeId("ch_3TestCharge")] = StripeInvoiceId("in_1")

        await _receive(w, "charge_refunded")

        issued = (await w.all_issued())[0]
        assert issued.is_revoked
        assert (await w.installed_for(user))[0].status == LicenseStatus.REVOKED

    _run(scenario)


def test_a_refund_delivered_again_changes_nothing_more() -> None:
    async def scenario(w: World) -> None:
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

    _run(scenario)


def test_a_refund_that_is_not_in_full_revokes_nothing() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        # Stripe says no invoice was fully refunded: the fake knows of none.

        await _receive(w, "charge_refunded")

        assert not (await w.all_issued())[0].is_revoked
        assert (await w.installed_for(user))[0].status == LicenseStatus.ACTIVE

    _run(scenario)


def test_a_license_that_was_revoked_is_not_issued_again_by_a_later_reconcile() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        w.stripe.refunded[StripeChargeId("ch_3TestCharge")] = StripeInvoiceId("in_1")
        await _receive(w, "charge_refunded")

        issued = await w.reconcile(subscription, at=days(1))

        assert issued == []
        assert len(await w.all_issued()) == 1

    _run(scenario)


# The cron


def _sync_use_case(w: World) -> Any:
    use_case = object.__new__(SyncSubscriptionsUseCase)
    use_case._ports = cast(  # type: ignore[misc]
        Any,
        SimpleNamespace(
            domain_storage_engine=w.engine,
            stripe_client=w.stripe,
            email_sender=w.email,
        ),
    )
    use_case._global_properties = cast(  # type: ignore[misc]
        Any, SimpleNamespace(license_signing_key=KEY)
    )
    return use_case


async def _sync(w: World) -> None:
    await _sync_use_case(w)._execute(
        JupiterBackgroundMutationContext(domain_context=context_at(NOW)),
        SyncSubscriptionsArgs(),
    )


def test_the_cron_issues_what_the_webhook_missed() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await _sync(w)

        assert len(await w.all_issued()) == 1
        assert len(await w.installed_for(user)) == 1

        # Running it again, an hour later, does nothing more.
        await _sync(w)
        assert len(await w.all_issued()) == 1

    _run(scenario)


def test_one_subscription_failing_does_not_stop_the_others() -> None:
    async def scenario(w: World) -> None:
        broken = StripeSubscriptionId("sub_Broken")
        user = await w.user()
        other = await w.user()
        await w.subscription(await w.customer(user), stripe_id=broken)
        fine = await w.subscription(await w.customer(other))
        w.stripe.fail_for = {broken}
        w.stripe.open_subscription_ids = [broken, fine.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await _sync(w)

        assert await w.installed_for(user) == []
        assert len(await w.installed_for(other)) == 1

    _run(scenario)


def test_a_subscription_that_is_not_ours_is_left_alone_by_the_cron() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        customer = await w.customer(user)
        foreign = StripeSubscriptionId("sub_Foreign")
        w.stripe.subscriptions[foreign] = StripeSubscriptionSnapshot(
            subscription_id=foreign,
            customer_id=customer.stripe_customer_id,
            status=SubscriptionStatus.ACTIVE,
            price_lookup_key=None,
            current_period_end=days(30),
            cancel_at_period_end=False,
            licensee_name=None,
            origin=None,
        )
        w.stripe.open_subscription_ids = [foreign]
        w.stripe.invoices = [invoice(1, 0, 30, subscription="sub_Foreign")]

        await _sync(w)

        assert await w.all_issued() == []
        assert await w.subscriptions.find_by_stripe_subscription_id(foreign) is None

    _run(scenario)


def test_a_subscription_of_another_deployment_is_left_alone_by_the_cron() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        customer = await w.customer(user)
        theirs = StripeSubscriptionId("sub_Theirs")
        w.stripe.subscriptions[theirs] = StripeSubscriptionSnapshot(
            subscription_id=theirs,
            customer_id=customer.stripe_customer_id,
            status=SubscriptionStatus.ACTIVE,
            price_lookup_key=PriceLookupKey.HOSTED_MONTHLY,
            current_period_end=days(30),
            cancel_at_period_end=False,
            licensee_name=None,
            origin=OTHER_ORIGIN,
        )
        mine = await w.subscription(customer)
        w.stripe.open_subscription_ids = [theirs, mine.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await _sync(w)

        assert await w.subscriptions.find_by_stripe_subscription_id(theirs) is None
        assert len(await w.installed_for(user)) == 1

    _run(scenario)


# Checkout and portal


def _logged_in(user: User) -> JupiterLoggedInMutationContext:
    return JupiterLoggedInMutationContext(
        domain_context=context_at(NOW),
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )


def _ports(w: World) -> Any:
    return SimpleNamespace(
        domain_storage_engine=w.engine,
        stripe_client=w.stripe,
        email_sender=w.email,
    )


def _checkout_args(
    key: PriceLookupKey = PriceLookupKey.HOSTED_MONTHLY,
) -> CreateCheckoutSessionArgs:
    return CreateCheckoutSessionArgs(
        price_lookup_key=key,
        success_url=SystemUrl("https://app.example.com/account?paid=1"),
        cancel_url=SystemUrl("https://app.example.com/account"),
        portal_return_url=SystemUrl("https://app.example.com/billing"),
    )


def _at_stripe(
    w: World,
    customer: Customer,
    status: SubscriptionStatus,
    stripe_id: str = "sub_AtStripe",
) -> None:
    """A subscription Stripe has, whether or not the mirror has heard of it."""
    subscription_id = StripeSubscriptionId(stripe_id)
    w.stripe.subscriptions[subscription_id] = StripeSubscriptionSnapshot(
        subscription_id=subscription_id,
        customer_id=customer.stripe_customer_id,
        status=status,
        price_lookup_key=PriceLookupKey.HOSTED_MONTHLY,
        current_period_end=days(30),
        cancel_at_period_end=False,
        licensee_name=None,
        origin=ORIGIN,
    )
    w.stripe.open_subscription_ids.append(subscription_id)


async def _checkout(w: World, user: User, args: CreateCheckoutSessionArgs) -> Any:
    use_case = object.__new__(CreateCheckoutSessionUseCase)
    use_case._ports = _ports(w)  # type: ignore[misc]
    return await use_case._perform_mutation(
        NoOpProgressReporter(), _logged_in(user), args
    )


def test_a_user_who_subscribes_for_the_first_time_becomes_a_customer_and_goes_to_checkout() -> (
    None
):
    async def scenario(w: World) -> None:
        user = await w.user()

        result = await _checkout(w, user, _checkout_args(PriceLookupKey.HOSTED_YEARLY))

        assert result.destination == CheckoutDestination.CHECKOUT
        assert str(result.url) == "https://checkout.stripe.test/session"
        customer = await w.customers.find_by_user_ref_id(user.ref_id)
        assert customer is not None
        assert customer.user_ref_id == user.ref_id
        assert w.stripe.created_customers == [
            (str(user.email_address), "Ada Lovelace", user.ref_id)
        ]
        assert w.stripe.checkouts == [
            {
                "customer_id": customer.stripe_customer_id,
                "price_lookup_key": PriceLookupKey.HOSTED_YEARLY,
                "customer_ref_id": customer.ref_id,
                "licensee_name": LicenseeName("Ada Lovelace"),
                "success_url": "https://app.example.com/account?paid=1",
                "cancel_url": "https://app.example.com/account",
                "previous_session_id": None,
            }
        ]

    _run(scenario)


def test_a_customer_is_made_once() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()

        await _checkout(w, user, _checkout_args())
        await _checkout(w, user, _checkout_args())

        assert len(w.stripe.created_customers) == 1
        assert len(w.stripe.checkouts) == 2
        assert (
            len(await w.customers.find_all(parent_ref_id=THE_COMMERCE_DOMAIN_REF_ID))
            == 1
        )

    _run(scenario)


@pytest.mark.parametrize(
    "status",
    [
        SubscriptionStatus.ACTIVE,
        SubscriptionStatus.TRIALING,
        SubscriptionStatus.PAST_DUE,
        SubscriptionStatus.UNPAID,
    ],
)
def test_a_user_who_already_has_a_hosted_subscription_is_sent_to_the_portal(
    status: SubscriptionStatus,
) -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        customer = await w.customer(user)
        _at_stripe(w, customer, status)

        result = await _checkout(w, user, _checkout_args())

        assert result.destination == CheckoutDestination.PORTAL
        assert str(result.url) == "https://billing.stripe.test/session"
        assert w.stripe.checkouts == []
        assert w.stripe.portals == [
            (customer.stripe_customer_id, "https://app.example.com/billing")
        ]

    _run(scenario)


@pytest.mark.parametrize(
    "status",
    [SubscriptionStatus.CANCELED, SubscriptionStatus.INCOMPLETE_EXPIRED],
)
def test_a_user_whose_subscription_ended_can_subscribe_again(
    status: SubscriptionStatus,
) -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        customer = await w.customer(user)
        _at_stripe(w, customer, status)

        result = await _checkout(w, user, _checkout_args())

        assert result.destination == CheckoutDestination.CHECKOUT

    _run(scenario)


def test_the_mirror_being_behind_stripe_does_not_stop_someone_subscribing_again() -> (
    None
):
    async def scenario(w: World) -> None:
        user = await w.user()
        # Canceled at Stripe, which the mirror has not heard of yet.
        await w.subscription(await w.customer(user), status=SubscriptionStatus.ACTIVE)

        result = await _checkout(w, user, _checkout_args())

        assert result.destination == CheckoutDestination.CHECKOUT

    _run(scenario)


def test_open_checkouts_are_ended_before_stripe_is_asked_what_was_bought() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        await w.customer(user)
        w.stripe.previous_session_id = StripeCheckoutSessionId("cs_test_Before")

        await _checkout(w, user, _checkout_args())

        assert w.stripe.calls == [
            "expire_checkouts",
            "list_subscriptions",
            "create_checkout",
        ]
        assert w.stripe.checkouts[0]["previous_session_id"] == StripeCheckoutSessionId(
            "cs_test_Before"
        )

    _run(scenario)


def test_a_second_checkout_started_at_the_same_moment_says_to_try_again() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        w.stripe.checkout_in_progress = True

        with pytest.raises(InputValidationError, match="already being started"):
            await _checkout(w, user, _checkout_args())

    _run(scenario)


def test_a_license_for_an_instance_cannot_be_bought_as_a_user() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()

        with pytest.raises(InputValidationError, match="hosted"):
            await _checkout(w, user, _checkout_args(PriceLookupKey.SELFHOSTED_YEARLY))

        assert w.stripe.created_customers == []

    _run(scenario)


async def _portal(w: World, user: User) -> Any:
    use_case = object.__new__(CreatePortalSessionUseCase)
    use_case._ports = _ports(w)  # type: ignore[misc]
    return await use_case._perform_mutation(
        NoOpProgressReporter(),
        _logged_in(user),
        CreatePortalSessionArgs(
            return_url=SystemUrl("https://app.example.com/account")
        ),
    )


def test_the_portal_opens_for_a_customer() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        customer = await w.customer(user)

        result = await _portal(w, user)

        assert str(result.url) == "https://billing.stripe.test/session"
        assert w.stripe.portals == [
            (customer.stripe_customer_id, "https://app.example.com/account")
        ]

    _run(scenario)


def test_the_portal_has_nothing_to_show_someone_who_never_bought() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()

        with pytest.raises(InputValidationError, match="no subscription"):
            await _portal(w, user)

        assert w.stripe.portals == []

    _run(scenario)


# Closing an account


def test_closing_an_account_cancels_what_the_user_pays_for() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        other = await w.user()
        other_subscription = await w.subscription(
            await w.customer(other), stripe_id=StripeSubscriptionId("sub_Other")
        )
        w.stripe.open_subscription_ids = [
            subscription.stripe_subscription_id,
            other_subscription.stripe_subscription_id,
        ]

        count = await CancelUserSubscriptionsService(
            cast(Any, w.engine), w.stripe
        ).do_it(user.ref_id)

        assert count == 1
        assert w.stripe.canceled == [subscription.stripe_subscription_id]

    _run(scenario)


def test_cancelling_twice_does_nothing_the_second_time() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        service = CancelUserSubscriptionsService(cast(Any, w.engine), w.stripe)

        await service.do_it(user.ref_id)
        # Stripe lists no open subscriptions of a customer once they are canceled.
        w.stripe.open_subscription_ids = []
        count = await service.do_it(user.ref_id)

        assert count == 0
        assert w.stripe.canceled == [subscription.stripe_subscription_id]

    _run(scenario)


def test_a_user_who_never_bought_anything_does_not_make_stripe_be_asked() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()

        count = await CancelUserSubscriptionsService(
            cast(Any, w.engine), w.stripe
        ).do_it(user.ref_id)

        assert count == 0
        assert w.stripe.asked_of_stripe == 0

    _run(scenario)


# Billing pages


def _readonly_for(user: User) -> Any:
    return SimpleNamespace(
        auth_token=SimpleNamespace(), user=user, workspace=SimpleNamespace()
    )


async def _read(w: World, use_case_cls: Any, user: User, args: Any) -> Any:
    use_case = object.__new__(use_case_cls)
    return await use_case._perform_transactional_read(w.uow, _readonly_for(user), args)


def test_billing_is_empty_for_a_user_who_never_started_a_checkout() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()

        result = await _read(w, LoadBillingUseCase, user, LoadBillingArgs())

        assert result.customer is None
        assert result.subscriptions == []
        assert result.invoices == []

    _run(scenario)


def test_billing_has_what_the_user_bought_and_nobody_elses() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        other = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        other_subscription = await w.subscription(
            await w.customer(other), stripe_id=StripeSubscriptionId("sub_Other")
        )
        w.stripe.invoices = [invoice(2, 0, 30)]
        await w.reconcile(other_subscription)

        result = await _read(w, LoadBillingUseCase, user, LoadBillingArgs())

        assert result.customer is not None
        assert str(result.customer.email) == "ada@example.com"
        assert [found.ref_id for found in result.subscriptions] == [subscription.ref_id]
        assert [found.stripe_invoice_id for found in result.invoices] == [
            StripeInvoiceId("in_1")
        ]

    _run(scenario)


def test_a_subscription_and_its_invoices_load_for_their_owner() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]

        loaded = await _read(
            w,
            SubscriptionLoadUseCase,
            user,
            SubscriptionLoadArgs(ref_id=subscription.ref_id),
        )
        invoice_loaded = await _read(
            w,
            InvoiceLoadUseCase,
            user,
            InvoiceLoadArgs(ref_id=issued.ref_id),
        )

        assert loaded.subscription.ref_id == subscription.ref_id
        assert [found.ref_id for found in loaded.invoices] == [issued.ref_id]
        assert invoice_loaded.invoice.ref_id == issued.ref_id
        assert invoice_loaded.subscription.ref_id == subscription.ref_id
        # What a license is signed as is not what is shown.
        assert not hasattr(invoice_loaded.invoice, "token")

    _run(scenario)


def test_someone_elses_subscription_and_invoice_are_not_found() -> None:
    async def scenario(w: World) -> None:
        owner = await w.user()
        stranger = await w.user()
        subscription = await w.subscription(await w.customer(owner))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]
        # A user who has no customer at all gets the same answer.
        await w.customer(stranger)

        with pytest.raises(SubscriptionNotFoundError):
            await _read(
                w,
                SubscriptionLoadUseCase,
                stranger,
                SubscriptionLoadArgs(ref_id=subscription.ref_id),
            )
        with pytest.raises(IssuedLicenseNotFoundError):
            await _read(
                w,
                InvoiceLoadUseCase,
                stranger,
                InvoiceLoadArgs(ref_id=issued.ref_id),
            )

    _run(scenario)


def test_a_subscription_that_does_not_exist_is_not_found_either() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        await w.customer(user)

        with pytest.raises(SubscriptionNotFoundError):
            await _read(
                w,
                SubscriptionLoadUseCase,
                user,
                SubscriptionLoadArgs(ref_id=EntityId("999")),
            )

    _run(scenario)


async def _invoice_page(w: World, user: User, ref_id: EntityId) -> Any:
    use_case = object.__new__(CreateInvoicePageUseCase)
    use_case._ports = SimpleNamespace(  # type: ignore[misc, assignment]
        domain_storage_engine=_Engine(w.uow), stripe_client=w.stripe
    )
    return await use_case._perform_mutation(
        NoOpProgressReporter(),
        cast(Any, _readonly_for(user)),
        CreateInvoicePageArgs(ref_id=ref_id),
    )


def test_an_invoice_has_a_page_at_stripe_for_its_owner() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]

        result = await _invoice_page(w, user, issued.ref_id)

        assert str(result.url) == "https://invoice.stripe.test/i/in_1"

    _run(scenario)


def test_someone_elses_invoice_has_no_page_and_stripe_is_not_asked() -> None:
    async def scenario(w: World) -> None:
        owner = await w.user()
        stranger = await w.user()
        subscription = await w.subscription(await w.customer(owner))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]
        await w.customer(stranger)
        asked_before = w.stripe.asked_of_stripe

        with pytest.raises(IssuedLicenseNotFoundError):
            await _invoice_page(w, stranger, issued.ref_id)

        assert w.stripe.asked_of_stripe == asked_before

    _run(scenario)


def test_an_invoice_stripe_has_no_page_for_says_so() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]
        w.stripe.invoices_without_a_page = {StripeInvoiceId("in_1")}

        with pytest.raises(InputValidationError, match="no page"):
            await _invoice_page(w, user, issued.ref_id)

    _run(scenario)


# The self-hosted store

SELF_HOSTED_SUBSCRIPTION_ID = StripeSubscriptionId("sub_SelfHosted")
SESSION_ID = StripeCheckoutSessionId("cs_test_SelfHosted")


async def _self_hosted_purchase(
    w: World,
    *,
    licensee: str | None = "The Smiths",
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
) -> Subscription:
    """Someone with no account who bought a license, and a year they paid for."""
    subscription = await w.subscription(
        await w.customer(None),
        PriceLookupKey.SELFHOSTED_YEARLY,
        stripe_id=SELF_HOSTED_SUBSCRIPTION_ID,
        status=status,
        licensee=licensee,
    )
    w.stripe.open_subscription_ids = [SELF_HOSTED_SUBSCRIPTION_ID]
    w.stripe.invoices = [
        invoice(1, 0, 365, subscription=str(SELF_HOSTED_SUBSCRIPTION_ID))
    ]
    return subscription


def _renewal() -> StripeInvoiceSnapshot:
    return invoice(2, 365, 730, subscription=str(SELF_HOSTED_SUBSCRIPTION_ID))


def _session(**changes: Any) -> StripeCheckoutSessionSnapshot:
    """A Checkout session this deployment made for the self-hosted license, paid."""
    fields: dict[str, Any] = {
        "session_id": SESSION_ID,
        "is_paid": True,
        "subscription_id": SELF_HOSTED_SUBSCRIPTION_ID,
        "price_lookup_key": PriceLookupKey.SELFHOSTED_YEARLY,
        "origin": ORIGIN,
    }
    return StripeCheckoutSessionSnapshot(**{**fields, **changes})


# Delivery


def test_a_self_hosted_license_is_emailed_to_its_buyer_when_it_is_issued() -> None:
    async def scenario(w: World) -> None:
        await _self_hosted_purchase(w)

        await _sync(w)

        issued = (await w.all_issued())[0]
        assert len(w.email.sent) == 1
        message = w.email.sent[0]
        assert message.to == "ada@example.com"
        assert message.subject == "Your Thrive license"
        assert [a.file_name for a in message.attachments] == [
            f"thrive-{days(365).as_date()}.thrive-license"
        ]
        assert message.attachments[0].text == str(issued.token)
        assert "The Smiths" in message.html
        assert "https://billing.stripe.test/login" in message.html
        assert issued.last_emailed_at == NOW

        # An hour later, with nothing new, nothing is sent again.
        await _sync(w)
        assert len(w.email.sent) == 1

    _run(scenario)


def test_the_name_on_the_license_is_escaped_in_the_email() -> None:
    async def scenario(w: World) -> None:
        await _self_hosted_purchase(w, licensee="<b>Smiths</b> & Co")

        await _sync(w)

        html = w.email.sent[0].html
        assert "<b>Smiths</b>" not in html
        assert "&lt;b&gt;Smiths&lt;/b&gt; &amp; Co" in html

    _run(scenario)


def test_the_email_leaves_out_the_portal_when_there_is_no_login_page() -> None:
    async def scenario(w: World) -> None:
        w.stripe.portal_url = None
        await _self_hosted_purchase(w)

        await _sync(w)

        assert "billing portal" not in w.email.sent[0].html
        assert len(w.email.sent[0].attachments) == 1

    _run(scenario)


def test_a_hosted_license_is_installed_and_not_emailed() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await _sync(w)

        assert len(await w.installed_for(user)) == 1
        assert w.email.sent == []

    _run(scenario)


def test_an_email_that_failed_is_sent_by_the_next_sync() -> None:
    async def scenario(w: World) -> None:
        await _self_hosted_purchase(w)
        w.email.failing = True

        await _sync(w)

        issued = (await w.all_issued())[0]
        assert issued.last_emailed_at is None
        assert w.email.sent == []

        w.email.failing = False
        await _sync(w)

        assert len(w.email.sent) == 1
        assert (await w.all_issued())[0].last_emailed_at == NOW

    _run(scenario)


def test_a_renewal_is_emailed_as_a_file_of_its_own() -> None:
    async def scenario(w: World) -> None:
        await _self_hosted_purchase(w)
        await _sync(w)
        w.stripe.invoices.append(_renewal())

        await _sync(w)

        assert len(w.email.sent) == 2
        first, second = w.email.sent
        assert first.attachments[0].file_name != second.attachments[0].file_name
        assert second.attachments[0].file_name == (
            f"thrive-{days(730).as_date()}.thrive-license"
        )
        assert first.attachments[0].text != second.attachments[0].text

    _run(scenario)


def test_only_the_latest_of_several_waiting_licenses_is_sent_and_all_are_marked() -> (
    None
):
    async def scenario(w: World) -> None:
        await _self_hosted_purchase(w)
        w.email.failing = True
        await _sync(w)
        w.stripe.invoices.append(_renewal())
        w.email.failing = False

        await _sync(w)

        issued = await w.all_issued()
        assert len(issued) == 2
        assert len(w.email.sent) == 1
        latest = max(issued, key=lambda i: i.ends_at)
        assert w.email.sent[0].attachments[0].text == str(latest.token)
        assert all(i.last_emailed_at is not None for i in issued)

    _run(scenario)


def test_a_revoked_license_is_not_emailed() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]
        await w.issued.save(issued.revoke(context_at(NOW)))

        await _sync(w)

        assert w.email.sent == []

    _run(scenario)


def test_a_buyer_stripe_has_no_email_for_is_not_emailed() -> None:
    async def scenario(w: World) -> None:
        customer = await w.customers.create(
            Customer.new_customer(
                context_at(days(-50)),
                commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                stripe_customer_id=StripeCustomerId("cus_NoEmail"),
                user_ref_id=None,
                email=None,
                stripe_name=None,
            )
        )
        await w.subscription(
            customer,
            PriceLookupKey.SELFHOSTED_YEARLY,
            stripe_id=SELF_HOSTED_SUBSCRIPTION_ID,
        )
        w.stripe.open_subscription_ids = [SELF_HOSTED_SUBSCRIPTION_ID]
        w.stripe.invoices = [
            invoice(1, 0, 365, subscription=str(SELF_HOSTED_SUBSCRIPTION_ID))
        ]

        await _sync(w)

        assert len(await w.all_issued()) == 1
        assert w.email.sent == []

    _run(scenario)


# Starting the purchase


def _guest_mutation(use_case_cls: Any, w: World) -> Any:
    use_case = object.__new__(use_case_cls)
    use_case._ports = SimpleNamespace(  # type: ignore[misc]
        domain_storage_engine=w.engine,
        stripe_client=w.stripe,
        email_sender=w.email,
    )
    return use_case


def test_starting_a_self_hosted_checkout_asks_stripe_for_a_session() -> None:
    async def scenario(w: World) -> None:
        use_case = _guest_mutation(StartSelfHostedCheckoutUseCase, w)

        result = await use_case._execute(
            NoOpProgressReporter(),
            JupiterGuestMutationContext(
                auth_token=None, domain_context=context_at(NOW)
            ),
            StartSelfHostedCheckoutArgs(
                licensee_name=LicenseeName("The Smiths"),
                success_url=SystemUrl(
                    "https://app.example.com/app/public/store/self-hosted/success"
                ),
                cancel_url=SystemUrl(
                    "https://app.example.com/app/public/store/self-hosted"
                ),
            ),
        )

        assert str(result.url) == "https://checkout.stripe.test/self-hosted"
        assert w.stripe.self_hosted_checkouts == [
            (
                "The Smiths",
                "https://app.example.com/app/public/store/self-hosted/success",
                "https://app.example.com/app/public/store/self-hosted",
            )
        ]
        # Nothing is stored until Stripe says someone paid.
        assert (
            await w.customers.find_all_by_email(EmailAddress("ada@example.com")) == []
        )

    _run(scenario)


# Stamping what is ours in Stripe


def _with_origin(
    snapshot: StripeSubscriptionSnapshot, origin: StripeOrigin
) -> StripeSubscriptionSnapshot:
    """What Stripe says of a subscription, when it says it came from there."""
    return StripeSubscriptionSnapshot(
        subscription_id=snapshot.subscription_id,
        customer_id=snapshot.customer_id,
        status=snapshot.status,
        price_lookup_key=snapshot.price_lookup_key,
        current_period_end=snapshot.current_period_end,
        cancel_at_period_end=snapshot.cancel_at_period_end,
        licensee_name=snapshot.licensee_name,
        origin=origin,
    )


def _stamped_snapshots(
    w: World, customer: Customer, subscription: Subscription, *, customer_origin: Any
) -> None:
    """Say, in the fake Stripe, who made the customer, and that the subscription is ours."""
    w.stripe.customers[customer.stripe_customer_id] = StripeCustomerSnapshot(
        customer_id=customer.stripe_customer_id,
        email=customer.email,
        name="Ada Lovelace",
        origin=customer_origin,
    )
    w.stripe.subscriptions[subscription.stripe_subscription_id] = _with_origin(
        w.stripe.subscriptions[subscription.stripe_subscription_id], ORIGIN
    )


def test_a_customer_without_a_stamp_is_stamped_in_stripe() -> None:
    async def scenario(w: World) -> None:
        subscription = await w.subscription(await w.customer(None))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await _sync(w)

        assert len(w.stripe.stamped_customers) == 1
        assert w.stripe.stamped_subscriptions == [subscription.stripe_subscription_id]

    _run(scenario)


def test_an_invoice_without_a_stamp_is_stamped_in_stripe() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30), invoice(2, -30, 0, origin=ORIGIN)]

        await _sync(w)

        assert w.stripe.stamped_invoices == [StripeInvoiceId("in_1")]

    _run(scenario)


def test_what_already_has_a_stamp_is_not_stamped_again() -> None:
    async def scenario(w: World) -> None:
        customer = await w.customer(None)
        subscription = await w.subscription(customer)
        _stamped_snapshots(w, customer, subscription, customer_origin=ORIGIN)
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await _sync(w)

        assert w.stripe.stamped_customers == []
        assert w.stripe.stamped_subscriptions == []

    _run(scenario)


def test_a_customer_of_another_deployment_is_not_stamped() -> None:
    async def scenario(w: World) -> None:
        customer = await w.customer(None)
        subscription = await w.subscription(customer)
        _stamped_snapshots(w, customer, subscription, customer_origin=OTHER_ORIGIN)
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]

        await _sync(w)

        assert w.stripe.stamped_customers == []

    _run(scenario)


def test_a_subscription_of_another_deployment_is_not_stamped() -> None:
    async def scenario(w: World) -> None:
        customer = await w.customer(None)
        subscription = await w.subscription(customer)
        w.stripe.subscriptions[subscription.stripe_subscription_id] = _with_origin(
            w.stripe.subscriptions[subscription.stripe_subscription_id], OTHER_ORIGIN
        )
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]

        await _sync(w)

        assert w.stripe.stamped_customers == []
        assert w.stripe.stamped_subscriptions == []

    _run(scenario)


def test_a_stamp_that_fails_does_not_stop_the_license() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.stamp_fails = True
        w.stripe.open_subscription_ids = [subscription.stripe_subscription_id]
        w.stripe.invoices = [invoice(1, 0, 30)]

        await _sync(w)

        assert len(await w.all_issued()) == 1

    _run(scenario)


# Managing the subscription


def test_the_portal_login_is_the_one_stripe_was_set_up_with() -> None:
    async def scenario(w: World) -> None:
        use_case = _guest_mutation(LoadSelfHostedPortalUseCase, w)

        result = await use_case._execute(
            cast(Any, SimpleNamespace()), LoadSelfHostedPortalArgs()
        )

        assert result.login_url == URL("https://billing.stripe.test/login")

    _run(scenario)


def test_without_a_portal_login_it_is_an_error() -> None:
    async def scenario(w: World) -> None:
        w.stripe.portal_url = None
        use_case = _guest_mutation(LoadSelfHostedPortalUseCase, w)

        with pytest.raises(StripeClient.PortalLoginNotConfiguredError):
            await use_case._execute(
                cast(Any, SimpleNamespace()), LoadSelfHostedPortalArgs()
            )

    _run(scenario)


# The success page


async def _checkout_result(w: World) -> Any:
    use_case = _guest_mutation(LoadSelfHostedCheckoutResultUseCase, w)
    return await use_case._execute(
        cast(Any, SimpleNamespace()),
        LoadSelfHostedCheckoutResultArgs(checkout_session_id=SESSION_ID),
    )


def test_a_paid_self_hosted_purchase_hands_over_the_license_file() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.READY
        assert result.license_file.file_name == (
            f"thrive-{days(365).as_date()}.thrive-license"
        )
        assert result.license_file.text == issued.token
        assert str(result.license_file.licensee_name) == "The Smiths"
        assert result.license_file.ends_at == days(365)

    _run(scenario)


def test_the_license_file_is_the_latest_one_after_a_renewal() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        w.stripe.invoices.append(_renewal())
        issued = await w.reconcile(subscription)
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.license_file.text == max(issued, key=lambda i: i.ends_at).token

    _run(scenario)


def test_a_purchase_whose_license_is_not_issued_yet_is_waiting() -> None:
    async def scenario(w: World) -> None:
        await _self_hosted_purchase(w)
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.WAITING
        assert result.license_file is None

    _run(scenario)


def test_a_purchase_the_mirror_has_not_heard_of_yet_is_waiting() -> None:
    async def scenario(w: World) -> None:
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.WAITING

    _run(scenario)


def test_a_session_that_made_no_subscription_yet_is_waiting() -> None:
    async def scenario(w: World) -> None:
        w.stripe.sessions[SESSION_ID] = _session(subscription_id=None)

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.WAITING

    _run(scenario)


def test_a_purchase_that_was_not_paid_has_no_file() -> None:
    async def scenario(w: World) -> None:
        w.stripe.sessions[SESSION_ID] = _session(is_paid=False)

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.NOT_PAID
        assert result.license_file is None

    _run(scenario)


def test_a_refunded_purchase_has_no_file() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]
        await w.issued.save(issued.revoke(context_at(NOW)))
        w.stripe.sessions[SESSION_ID] = _session()

        result = await _checkout_result(w)

        assert result.state == SelfHostedCheckoutState.REFUNDED
        assert result.license_file is None

    _run(scenario)


@pytest.mark.parametrize(
    "session",
    [
        None,
        _session(origin=OTHER_ORIGIN),
        _session(origin=None),
        _session(price_lookup_key=PriceLookupKey.HOSTED_MONTHLY),
        _session(price_lookup_key=None),
    ],
    ids=[
        "unknown",
        "another deployment's",
        "not stamped",
        "a hosted price",
        "not in the catalog",
    ],
)
def test_a_session_that_is_not_ours_to_hand_a_license_for_is_not_found(
    session: StripeCheckoutSessionSnapshot | None,
) -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        await w.reconcile(subscription)
        if session is not None:
            w.stripe.sessions[SESSION_ID] = session

        with pytest.raises(InputValidationError, match="can't be found"):
            await _checkout_result(w)

    _run(scenario)


# Email me my license


async def _email_me(w: World, address: str, at: Timestamp = NOW) -> Any:
    use_case = _guest_mutation(EmailMyLicenseUseCase, w)
    return await use_case._execute(
        NoOpProgressReporter(),
        JupiterGuestMutationContext(auth_token=None, domain_context=context_at(at)),
        EmailMyLicenseArgs(email_address=EmailAddress(address)),
    )


def test_a_buyer_can_have_their_license_emailed_again() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]

        await _email_me(w, "ada@example.com")

        assert len(w.email.sent) == 1
        assert w.email.sent[0].to == "ada@example.com"
        assert w.email.sent[0].attachments[0].text == str(issued.token)
        assert (await w.all_issued())[0].last_emailed_at == NOW

    _run(scenario)


def test_the_license_goes_to_the_address_on_record_whatever_the_case_asked_for() -> (
    None
):
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        await w.reconcile(subscription)

        await _email_me(w, "ADA@example.com")

        assert [message.to for message in w.email.sent] == ["ada@example.com"]

    _run(scenario)


def test_the_latest_license_is_the_one_emailed_again() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        w.stripe.invoices.append(_renewal())
        issued = await w.reconcile(subscription)

        await _email_me(w, "ada@example.com")

        latest = max(issued, key=lambda i: i.ends_at)
        assert w.email.sent[0].attachments[0].text == str(latest.token)

    _run(scenario)


def test_an_address_that_is_nobodys_gets_nothing_and_the_same_answer() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        await w.reconcile(subscription)

        stranger = await _email_me(w, "stranger@example.com")
        customer = await _email_me(w, "ada@example.com")

        assert w.email.sent[0].to == "ada@example.com"
        assert len(w.email.sent) == 1
        assert stranger == customer

    _run(scenario)


def test_a_subscription_that_is_over_is_not_emailed_again() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(
            w, status=SubscriptionStatus.CANCELED
        )
        await w.reconcile(subscription)

        await _email_me(w, "ada@example.com")

        assert w.email.sent == []

    _run(scenario)


def test_a_hosted_subscription_is_not_emailed() -> None:
    async def scenario(w: World) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)

        await _email_me(w, "ada@example.com")

        assert w.email.sent == []

    _run(scenario)


def test_a_revoked_license_is_not_emailed_again() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        issued = (await w.reconcile(subscription))[0]
        await w.issued.save(issued.revoke(context_at(NOW)))

        await _email_me(w, "ada@example.com")

        assert w.email.sent == []

    _run(scenario)


def test_asking_again_straight_away_sends_nothing_more_until_the_cooldown_is_over() -> (
    None
):
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        await w.reconcile(subscription)

        await _email_me(w, "ada@example.com")
        await _email_me(w, "ada@example.com", at=NOW.add_minutes(COOLDOWN_MINUTES - 1))
        assert len(w.email.sent) == 1

        await _email_me(w, "ada@example.com", at=NOW.add_minutes(COOLDOWN_MINUTES + 1))
        assert len(w.email.sent) == 2

    _run(scenario)


def test_a_license_that_was_just_delivered_is_not_sent_again_by_asking() -> None:
    async def scenario(w: World) -> None:
        await _self_hosted_purchase(w)
        await _sync(w)
        assert len(w.email.sent) == 1

        await _email_me(w, "ada@example.com")

        assert len(w.email.sent) == 1

    _run(scenario)


def test_a_failure_to_send_is_not_shown_to_whoever_asked() -> None:
    async def scenario(w: World) -> None:
        subscription = await _self_hosted_purchase(w)
        await w.reconcile(subscription)
        w.email.failing = True

        result = await _email_me(w, "ada@example.com")

        assert result is not None
        assert (await w.all_issued())[0].last_emailed_at is None

    _run(scenario)
