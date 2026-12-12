"""The PostgreSQL based commerce repositories: see `sqlite_repository.py`."""

from jupiter.core.commerce.domain import (
    THE_COMMERCE_DOMAIN_REF_ID,
    CommerceDomain,
    CommerceDomainNotFoundError,
    CommerceDomainRepository,
)
from jupiter.core.commerce.sub.customer.root import (
    Customer,
    CustomerAlreadyExistsError,
    CustomerNotFoundError,
    CustomerRepository,
)
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseAlreadyExistsError,
    IssuedLicenseNotFoundError,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.stripe_event.root import (
    StripeEvent,
    StripeEventAlreadyExistsError,
    StripeEventNotFoundError,
    StripeEventRepository,
)
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.subscription.root import (
    Subscription,
    SubscriptionAlreadyExistsError,
    SubscriptionNotFoundError,
    SubscriptionRepository,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import RealmCodecRegistry
from jupiter.framework.storage.postgres.repository import (
    PostgresLeafEntityRepository,
    PostgresRootEntityRepository,
)
from sqlalchemy import MetaData, func, select
from sqlalchemy.ext.asyncio import AsyncConnection


class PostgresCommerceDomainRepository(
    PostgresRootEntityRepository[CommerceDomain], CommerceDomainRepository
):
    """PostgreSQL implementation of the commerce domain repository."""

    async def load_the_commerce_domain(self) -> CommerceDomain:
        """Load the singleton commerce domain."""
        query_stmt = select(self._table).where(
            self._table.c.ref_id == THE_COMMERCE_DOMAIN_REF_ID.as_int(),
            self._table.c.archived.is_(False),
        )
        result = (await self._connection.execute(query_stmt)).first()
        if result is None:
            raise CommerceDomainNotFoundError("Commerce domain does not exist")
        return self._row_to_entity(result)


class PostgresCustomerRepository(
    PostgresLeafEntityRepository[Customer], CustomerRepository
):
    """PostgreSQL implementation of the customer repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry,
            connection,
            metadata,
            table_name="commerce_customer",
            already_exists_err_cls=CustomerAlreadyExistsError,
            not_found_err_cls=CustomerNotFoundError,
        )

    async def find_by_stripe_customer_id(
        self, stripe_customer_id: StripeCustomerId
    ) -> Customer | None:
        """The customer with this id in Stripe, if there is one."""
        query_stmt = select(self._table).where(
            self._table.c.stripe_customer_id == str(stripe_customer_id)
        )
        result = (await self._connection.execute(query_stmt)).first()
        return None if result is None else self._row_to_entity(result)

    async def find_by_user_ref_id(self, user_ref_id: EntityId) -> Customer | None:
        """The customer that is this user, if there is one."""
        query_stmt = select(self._table).where(
            self._table.c.user_ref_id == user_ref_id.as_int()
        )
        result = (await self._connection.execute(query_stmt)).first()
        return None if result is None else self._row_to_entity(result)

    async def find_all_by_email(self, email: EmailAddress) -> list[Customer]:
        """The customers Stripe has under this email, whatever its case, newest first."""
        query_stmt = (
            select(self._table)
            .where(func.lower(self._table.c.email) == str(email).lower())
            .order_by(self._table.c.ref_id.desc())
        )
        results = (await self._connection.execute(query_stmt)).all()
        return [self._row_to_entity(result) for result in results]


class PostgresSubscriptionRepository(
    PostgresLeafEntityRepository[Subscription], SubscriptionRepository
):
    """PostgreSQL implementation of the subscription repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry,
            connection,
            metadata,
            table_name="commerce_subscription",
            already_exists_err_cls=SubscriptionAlreadyExistsError,
            not_found_err_cls=SubscriptionNotFoundError,
        )

    async def find_by_stripe_subscription_id(
        self, stripe_subscription_id: StripeSubscriptionId
    ) -> Subscription | None:
        """The subscription with this id in Stripe, if there is one."""
        query_stmt = select(self._table).where(
            self._table.c.stripe_subscription_id == str(stripe_subscription_id)
        )
        result = (await self._connection.execute(query_stmt)).first()
        return None if result is None else self._row_to_entity(result)

    async def find_all_for_customer(
        self, customer_ref_id: EntityId
    ) -> list[Subscription]:
        """The subscriptions of a customer, newest first."""
        query_stmt = (
            select(self._table)
            .where(self._table.c.customer_ref_id == customer_ref_id.as_int())
            .order_by(self._table.c.ref_id.desc())
        )
        results = (await self._connection.execute(query_stmt)).all()
        return [self._row_to_entity(result) for result in results]


class PostgresIssuedLicenseRepository(
    PostgresLeafEntityRepository[IssuedLicense], IssuedLicenseRepository
):
    """PostgreSQL implementation of the issued license repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry,
            connection,
            metadata,
            table_name="commerce_issued_license",
            already_exists_err_cls=IssuedLicenseAlreadyExistsError,
            not_found_err_cls=IssuedLicenseNotFoundError,
        )

    async def find_by_subscription_and_invoice(
        self, subscription_ref_id: EntityId, stripe_invoice_id: StripeInvoiceId
    ) -> IssuedLicense | None:
        """The license issued for this paid period of a subscription, if any."""
        query_stmt = select(self._table).where(
            self._table.c.subscription_ref_id == subscription_ref_id.as_int(),
            self._table.c.stripe_invoice_id == str(stripe_invoice_id),
        )
        result = (await self._connection.execute(query_stmt)).first()
        return None if result is None else self._row_to_entity(result)

    async def find_all_for_subscription(
        self, subscription_ref_id: EntityId
    ) -> list[IssuedLicense]:
        """The licenses issued for a subscription, newest first."""
        query_stmt = (
            select(self._table)
            .where(self._table.c.subscription_ref_id == subscription_ref_id.as_int())
            .order_by(self._table.c.ref_id.desc())
        )
        results = (await self._connection.execute(query_stmt)).all()
        return [self._row_to_entity(result) for result in results]

    async def find_all_for_stripe_invoice(
        self, stripe_invoice_id: StripeInvoiceId
    ) -> list[IssuedLicense]:
        """The licenses issued for an invoice: one for each subscription it is of."""
        query_stmt = select(self._table).where(
            self._table.c.stripe_invoice_id == str(stripe_invoice_id)
        )
        results = (await self._connection.execute(query_stmt)).all()
        return [self._row_to_entity(result) for result in results]


class PostgresStripeEventRepository(
    PostgresLeafEntityRepository[StripeEvent], StripeEventRepository
):
    """PostgreSQL implementation of the processed Stripe events repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry,
            connection,
            metadata,
            table_name="commerce_stripe_event",
            already_exists_err_cls=StripeEventAlreadyExistsError,
            not_found_err_cls=StripeEventNotFoundError,
        )

    async def find_by_stripe_event_id(
        self, stripe_event_id: StripeEventId
    ) -> StripeEvent | None:
        """The processed event with this id, if there is one."""
        query_stmt = select(self._table).where(
            self._table.c.stripe_event_id == str(stripe_event_id)
        )
        result = (await self._connection.execute(query_stmt)).first()
        return None if result is None else self._row_to_entity(result)
