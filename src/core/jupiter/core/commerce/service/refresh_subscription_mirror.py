"""Bring the mirror of a subscription up to date with Stripe."""

import logging

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.root import Customer, CustomerRepository
from jupiter.core.commerce.sub.customer.stripe_customer_snapshot import (
    StripeCustomerSnapshot,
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
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainStorageEngine, DomainUnitOfWork

LOGGER = logging.getLogger(__name__)


class RefreshSubscriptionMirrorService:
    """Read a subscription and its customer from Stripe, and mirror them.

    Stripe owns the state, and this is the only code that writes the mirror, so
    it can always be rebuilt by running it again: it takes what Stripe says as
    it is, and changes nothing when nothing changed. The customer is made when
    this is the first time we hear of them, which is how someone who buys a
    self-hosted license without an account gets one. A customer we already have
    keeps its user.

    What is ours but carries no stamp is stamped here, in Stripe: the customer
    that Checkout makes for someone who buys without an account, and a
    subscription that was made by hand. So that everything of ours says where it
    is from, and can be found by it in Stripe's search. That is done on the
    webhook, and again by the hourly sync for whatever failed, or was there
    before the stamps. It never stops the mirroring: a stamp is a note for people.

    A subscription whose price isn't one of the catalog's wasn't made by us,
    and is left alone. So is one, or a customer, that was stamped by another
    deployment (another instance, environment or universe) that shares the
    Stripe account. What carries no stamp is taken: it was made by hand, or
    before there was one.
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
        if self._is_another_deployments(snapshot.origin):
            LOGGER.info(
                "Subscription %s was made by %s, not by this deployment: leaving it",
                subscription_id,
                snapshot.origin,
            )
            return None
        price_lookup_key = snapshot.price_lookup_key
        if price_lookup_key is None:
            LOGGER.warning(
                "Subscription %s has a price that isn't in the catalog: leaving it",
                subscription_id,
            )
            return None
        customer_snapshot = await self._stripe_client.retrieve_customer(
            snapshot.customer_id
        )
        if self._is_another_deployments(customer_snapshot.origin):
            LOGGER.info(
                "Customer %s was made by %s, not by this deployment: leaving it",
                snapshot.customer_id,
                customer_snapshot.origin,
            )
            return None

        await self._stamp_what_is_ours(snapshot, customer_snapshot)

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            customer = await self._mirror_customer(ctx, uow, customer_snapshot)
            return await self._mirror_subscription(
                ctx, uow, customer, snapshot, price_lookup_key
            )

    async def _stamp_what_is_ours(
        self,
        subscription_snapshot: StripeSubscriptionSnapshot,
        customer_snapshot: StripeCustomerSnapshot,
    ) -> None:
        """Say in Stripe where what we are about to mirror is from, if it doesn't."""
        if customer_snapshot.origin is None:
            try:
                await self._stripe_client.stamp_customer(customer_snapshot.customer_id)
            except Exception:
                LOGGER.exception(
                    "Could not stamp customer %s: the next sync tries again",
                    customer_snapshot.customer_id,
                )
        if subscription_snapshot.origin is None:
            try:
                await self._stripe_client.stamp_subscription(
                    subscription_snapshot.subscription_id
                )
            except Exception:
                LOGGER.exception(
                    "Could not stamp subscription %s: the next sync tries again",
                    subscription_snapshot.subscription_id,
                )

    def _is_another_deployments(self, origin: StripeOrigin | None) -> bool:
        """Whether something carries the stamp of a deployment that isn't this one."""
        return origin is not None and origin != self._stripe_client.origin

    async def _mirror_customer(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        customer_snapshot: StripeCustomerSnapshot,
    ) -> Customer:
        email = customer_snapshot.email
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
        channel = price_lookup_key.channel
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
                    licensee_name=snapshot.licensee_name,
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
            licensee_name=snapshot.licensee_name,
        )
        return await uow.get_for(Subscription).save(refreshed)
