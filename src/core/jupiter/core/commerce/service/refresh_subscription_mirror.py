"""Bring the mirror of a subscription up to date with Stripe."""

import logging

from jupiter.core.commerce.catalog import channel_for
from jupiter.core.commerce.customer.root import Customer, CustomerRepository
from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_customer_snapshot import StripeCustomerSnapshot
from jupiter.core.commerce.stripe_subscription_id import StripeSubscriptionId
from jupiter.core.commerce.stripe_subscription_snapshot import (
    StripeSubscriptionSnapshot,
)
from jupiter.core.commerce.subscription.root import Subscription, SubscriptionRepository
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import DomainStorageEngine, DomainUnitOfWork

LOGGER = logging.getLogger(__name__)

# What the metadata of a subscription calls the name a license is made out to.
LICENSEE_NAME_METADATA_KEY = "licensee_name"


class RefreshSubscriptionMirrorService:
    """Read a subscription and its customer from Stripe, and mirror them.

    Stripe owns the state, and this is the only code that writes the mirror, so
    it can always be rebuilt by running it again: it takes what Stripe says as
    it is, and changes nothing when nothing changed. The customer is made when
    this is the first time we hear of them, which is how someone who buys a
    self-hosted license without an account gets one. A customer we already have
    keeps its user.

    A subscription whose price isn't one of the catalog's wasn't made by us,
    and is left alone.
    """

    def __init__(
        self, domain_storage_engine: DomainStorageEngine, stripe_client: StripeClient
    ) -> None:
        """Constructor."""
        self._domain_storage_engine = domain_storage_engine
        self._stripe_client = stripe_client

    async def do_it(
        self, ctx: DomainContext, subscription_id: StripeSubscriptionId
    ) -> Subscription | None:
        """Mirror the subscription, or return None if it isn't ours."""
        # The calls to Stripe go before the transaction opens, so that it isn't
        # held while we wait.
        snapshot = await self._stripe_client.retrieve_subscription(subscription_id)
        price_lookup_key = _catalog_lookup_key_of(snapshot)
        if price_lookup_key is None:
            LOGGER.warning(
                "Subscription %s has price %r, which isn't in the catalog: leaving it",
                subscription_id,
                snapshot.price_lookup_key,
            )
            return None
        customer_snapshot = await self._stripe_client.retrieve_customer(
            snapshot.customer_id
        )

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            customer = await self._mirror_customer(ctx, uow, customer_snapshot)
            return await self._mirror_subscription(
                ctx, uow, customer, snapshot, price_lookup_key
            )

    async def _mirror_customer(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        customer_snapshot: StripeCustomerSnapshot,
    ) -> Customer:
        email = _email_of(customer_snapshot)
        customer = await uow.get(CustomerRepository).find_by_stripe_customer_id(
            customer_snapshot.customer_id
        )
        if customer is None:
            return await uow.get_for(Customer).create(
                Customer.new_customer(
                    ctx,
                    commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                    stripe_customer_id=customer_snapshot.customer_id,
                    user_ref_id=None,
                    email=email,
                    stripe_name=customer_snapshot.name,
                )
            )
        refreshed = customer.refresh(
            ctx, email=email, stripe_name=customer_snapshot.name
        )
        if refreshed is customer:
            return customer
        return await uow.get_for(Customer).save(refreshed)

    async def _mirror_subscription(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        customer: Customer,
        snapshot: StripeSubscriptionSnapshot,
        price_lookup_key: PriceLookupKey,
    ) -> Subscription:
        licensee_name = _licensee_name_of(snapshot)
        channel = channel_for(price_lookup_key)
        subscription = await uow.get(
            SubscriptionRepository
        ).find_by_stripe_subscription_id(snapshot.subscription_id)
        if subscription is None:
            return await uow.get_for(Subscription).create(
                Subscription.new_subscription(
                    ctx,
                    commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                    customer_ref_id=customer.ref_id,
                    stripe_subscription_id=snapshot.subscription_id,
                    channel=channel,
                    price_lookup_key=price_lookup_key,
                    status=snapshot.status,
                    current_period_end=snapshot.current_period_end,
                    cancel_at_period_end=snapshot.cancel_at_period_end,
                    licensee_name=licensee_name,
                )
            )
        # Whatever it was when it was last read, the mirror says what Stripe
        # says now, and a change of price (a plan change) shows here.
        refreshed = subscription.refresh(
            ctx,
            channel=channel,
            price_lookup_key=price_lookup_key,
            status=snapshot.status,
            current_period_end=snapshot.current_period_end,
            cancel_at_period_end=snapshot.cancel_at_period_end,
            licensee_name=licensee_name,
        )
        return await uow.get_for(Subscription).save(refreshed)


def _catalog_lookup_key_of(
    snapshot: StripeSubscriptionSnapshot,
) -> PriceLookupKey | None:
    """The catalog price of a subscription, or None if it has another."""
    if snapshot.price_lookup_key is None:
        return None
    try:
        return PriceLookupKey(snapshot.price_lookup_key)
    except ValueError:
        return None


def _email_of(customer_snapshot: StripeCustomerSnapshot) -> EmailAddress | None:
    """The email of a customer, or None if Stripe has none we can read."""
    if customer_snapshot.email is None:
        return None
    try:
        return EmailAddress(customer_snapshot.email)
    except InputValidationError:
        return None


def _licensee_name_of(snapshot: StripeSubscriptionSnapshot) -> LicenseeName | None:
    """The name a license is made out to, if the subscription says one."""
    raw = snapshot.metadata.get(LICENSEE_NAME_METADATA_KEY)
    if raw is None or raw.strip() == "":
        return None
    try:
        return LicenseeName(raw.strip())
    except InputValidationError:
        return None
