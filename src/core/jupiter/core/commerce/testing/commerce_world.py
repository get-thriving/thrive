"""A real SQLite database with what commerce and licensing keep, and a fake Stripe.

The older commerce tests run their use cases and services by hand against it,
in memory and fresh for each test. New tests use the ``world`` fixture instead
(ADR 0027).

Time is ``NOW``, and ``days`` counts from it.
"""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, TypeVar, cast

import jupiter.core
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
from jupiter.core.commerce.service.reconcile_subscription import (
    ReconcileSubscriptionService,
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
from jupiter.core.commerce.sub.stripe_event.stripe_webhook_event import (
    StripeWebhookEvent,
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
from jupiter.core.commerce.testing.stripe_events import (
    ORIGIN,
    SUBSCRIPTION_ID,
    WEBHOOK_SECRET,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment
from jupiter.core.common.system_url import SystemUrl
from jupiter.core.common.url import URL
from jupiter.core.features import UserFeatureFlagsControls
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
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from pydantic_core import to_jsonable_python
from sqlalchemy import MetaData, insert
from sqlalchemy.ext.asyncio import create_async_engine

NOW = Timestamp.from_unix_timestamp(1_800_000_000)


_T = TypeVar("_T")


# What this deployment signs licenses with, made up for the tests.
SIGNING_KEY = LicenseSigningKey(
    kid=LicenseKid("dev-1"), private_key=LicensePrivateKey.generate()
)


def days(days: float, from_time: Timestamp = NOW) -> Timestamp:
    """The time this many days from the given time, which can be negative."""
    return from_time.add_minutes(int(days * 24 * 60))


def context_at(at: Timestamp) -> DomainContext:
    """A domain context at ``at``."""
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


class FakeStripe(StripeClient):
    """Answers what commerce asks, and notes what it was asked to do."""

    @property
    def origin(self) -> StripeOrigin:
        """Stand in for ``StripeClient.origin``."""
        return ORIGIN

    def __init__(self) -> None:
        """A Stripe with nothing in it, and a portal login page."""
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
        # The test clock each customer made was put on, in the same order.
        self.customer_test_clocks: list[str | None] = []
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
        """Stand in for ``StripeClient.portal_login_url``."""
        return self.portal_url

    async def create_self_hosted_checkout_session(
        self,
        licensee_name: LicenseeName,
        success_url: SystemUrl,
        cancel_url: SystemUrl,
    ) -> URL:
        """Stand in for ``StripeClient.create_self_hosted_checkout_session``."""
        self.self_hosted_checkouts.append(
            (str(licensee_name), str(success_url), str(cancel_url))
        )
        return URL("https://checkout.stripe.test/self-hosted")

    async def retrieve_checkout_session(
        self, session_id: StripeCheckoutSessionId
    ) -> StripeCheckoutSessionSnapshot | None:
        """Stand in for ``StripeClient.retrieve_checkout_session``."""
        return self.sessions.get(session_id)

    def construct_event(
        self, payload: bytes, signature_header: str | None
    ) -> StripeWebhookEvent | None:
        """Stand in for ``StripeClient.construct_event``."""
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
        """Stand in for ``StripeClient.retrieve_subscription``."""
        self.asked_of_stripe += 1
        if subscription_id in self.fail_for:
            raise RuntimeError("Stripe is down")
        return self.subscriptions[subscription_id]

    async def retrieve_customer(
        self, customer_id: StripeCustomerId
    ) -> StripeCustomerSnapshot:
        """Stand in for ``StripeClient.retrieve_customer``."""
        return self.customers[customer_id]

    async def list_open_subscription_ids(
        self, customer_id: StripeCustomerId | None = None
    ) -> list[StripeSubscriptionId]:
        """Stand in for ``StripeClient.list_open_subscription_ids``."""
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
        """Stand in for ``StripeClient.list_paid_invoices``."""
        self.asked_of_stripe += 1
        return [i for i in self.invoices if i.subscription_id == subscription_id]

    async def find_fully_refunded_invoice(
        self, charge_id: StripeChargeId
    ) -> StripeInvoiceId | None:
        """Stand in for ``StripeClient.find_fully_refunded_invoice``."""
        return self.refunded.get(charge_id)

    async def retrieve_invoice_page_url(
        self, invoice_id: StripeInvoiceId
    ) -> URL | None:
        """Stand in for ``StripeClient.retrieve_invoice_page_url``."""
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
        """Stand in for ``StripeClient.create_customer``."""
        self.created_customers.append((str(email), name, user_ref_id))
        self.customer_test_clocks.append(test_clock_id)
        return StripeCustomerId(f"cus_Made{len(self.created_customers)}")

    async def expire_open_checkout_sessions(
        self, customer_id: StripeCustomerId
    ) -> StripeCheckoutSessionId | None:
        """Stand in for ``StripeClient.expire_open_checkout_sessions``."""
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
        """Stand in for ``StripeClient.create_checkout_session``."""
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
        """Stand in for ``StripeClient.create_portal_session``."""
        self.portals.append((customer_id, str(return_url)))
        return URL("https://billing.stripe.test/session")

    async def stamp_customer(self, customer_id: StripeCustomerId) -> None:
        """Stand in for ``StripeClient.stamp_customer``."""
        if self.stamp_fails:
            raise RuntimeError("Stripe is down")
        self.stamped_customers.append(customer_id)

    async def stamp_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        """Stand in for ``StripeClient.stamp_subscription``."""
        if self.stamp_fails:
            raise RuntimeError("Stripe is down")
        self.stamped_subscriptions.append(subscription_id)

    async def stamp_invoice(self, invoice_id: StripeInvoiceId) -> None:
        """Stand in for ``StripeClient.stamp_invoice``."""
        if self.stamp_fails:
            raise RuntimeError("Stripe is down")
        self.stamped_invoices.append(invoice_id)

    async def cancel_subscription(self, subscription_id: StripeSubscriptionId) -> None:
        """Stand in for ``StripeClient.cancel_subscription``."""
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


class FakeEmailSender(EmailSender):
    """Notes what it was asked to send, and can be made to fail."""

    def __init__(self) -> None:
        """A sender that has sent nothing yet."""
        self.sent: list[SentMessage] = []
        self.failing = False

    async def send_email(
        self, email_address: EmailAddress, verification_code: VerificationCodePlain
    ) -> None:
        """Stand in for ``EmailSender.send_email``."""
        raise NotImplementedError

    async def send_message(
        self,
        email_address: EmailAddress,
        subject: str,
        html_body: str,
        attachments: list[EmailAttachment],
    ) -> None:
        """Stand in for ``EmailSender.send_message``."""
        if self.failing:
            raise RuntimeError("The email service is down")
        self.sent.append(
            SentMessage(str(email_address), subject, html_body, attachments)
        )


class OneUnitOfWorkEngine:
    """Hands out the one unit of work of the test."""

    def __init__(self, uow: DomainUnitOfWork) -> None:
        """An engine that always hands out ``uow``."""
        self._uow = uow

    @asynccontextmanager
    async def get_unit_of_work(self) -> AsyncIterator[DomainUnitOfWork]:
        """The ``get_unit_of_work`` of the test."""
        yield self._uow


@dataclass
class CommerceWorld:
    """A database with what commerce and licensing keep, and a fake Stripe."""

    uow: DomainUnitOfWork
    users: SqliteUserRepository
    license_domains: SqliteLicenseDomainRepository
    licenses: SqliteLicenseRepository
    customers: SqliteCustomerRepository
    subscriptions: SqliteSubscriptionRepository
    issued: SqliteIssuedLicenseRepository
    stripe: FakeStripe = field(default_factory=FakeStripe)
    email: FakeEmailSender = field(default_factory=FakeEmailSender)
    _serial: int = 0

    @property
    def engine(self) -> OneUnitOfWorkEngine:
        """The ``engine`` of the test."""
        return OneUnitOfWorkEngine(self.uow)

    def reconciler(self, key: LicenseSigningKey | None = SIGNING_KEY) -> Any:
        """The ``reconciler`` of the test."""
        return ReconcileSubscriptionService(cast(Any, self.engine), self.stripe, key)

    async def user(self, name: str = "Ada Lovelace") -> User:
        """A user, with a license domain."""
        self._serial += 1
        ctx = context_at(days(-100))
        user = await self.users.create(
            User.new_standard_user_local(
                ctx=ctx,
                role=UserRole.STANDARD,
                email_address=EmailAddress(f"user{self._serial}@example.com"),
                name=UserName(name),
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
        """The ``reconcile`` of the test."""
        return cast(
            list[IssuedLicense],
            await self.reconciler().do_it(context_at(at), subscription),
        )

    async def installed_for(self, user: User) -> list[License]:
        """The ``installed_for`` of the test."""
        domain = await self.license_domains.load_by_parent(user.ref_id)
        return await self.licenses.find_all_for_holder(
            LicenseHolderKind.USER, domain.ref_id
        )

    async def all_issued(self) -> list[IssuedLicense]:
        """The ``all_issued`` of the test."""
        return await self.issued.find_all(parent_ref_id=THE_COMMERCE_DOMAIN_REF_ID)


@asynccontextmanager
async def commerce_world() -> AsyncIterator[CommerceWorld]:
    """A fresh in-memory database with commerce's one domain, and a fake Stripe."""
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
        yield CommerceWorld(
            uow, users, license_domains, licenses, customers, subscriptions, issued
        )
    await engine.dispose()


def run_in_commerce_world(scenario: Callable[[CommerceWorld], Awaitable[_T]]) -> _T:
    """Run ``scenario`` in a fresh commerce world, and give what it gives."""

    async def go() -> _T:
        """The ``go`` of the test."""
        async with commerce_world() as the_world:
            return await scenario(the_world)

    return asyncio.run(go())
