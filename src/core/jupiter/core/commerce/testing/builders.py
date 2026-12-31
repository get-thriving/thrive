"""Builders for what commerce mirrors of Stripe, in a `World`.

They write the mirror directly, as reconciling would have left it, so that a
test of what reads it does not have to go through Stripe first.
"""

from jupiter.core.commerce.domain import THE_COMMERCE_DOMAIN_REF_ID
from jupiter.core.commerce.sub.customer.root import Customer
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import Subscription
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.testing.builders import dev_token
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp


def days_from_now(world: World, days: float) -> Timestamp:
    """The world's time, moved by ``days``, which can be negative."""
    return world.time.get_current_time().add_minutes(int(days * 24 * 60))


async def a_customer(
    world: World,
    stripe_customer_id: str = "cus_1",
    *,
    user_ref_id: EntityId | None = None,
    email: str | None = "buyer@example.com",
    stripe_name: str | None = None,
) -> Customer:
    """A customer in the mirror, a user's when ``user_ref_id`` is given."""
    async with world.uow() as uow:
        return await uow.get_for(Customer).create(
            Customer.new_customer(
                world.domain_context(),
                commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                stripe_customer_id=StripeCustomerId(stripe_customer_id),
                user_ref_id=user_ref_id,
                email=EmailAddress(email) if email is not None else None,
                stripe_name=stripe_name,
            )
        )


async def a_subscription(
    world: World,
    customer: Customer,
    stripe_subscription_id: str = "sub_1",
    *,
    price_lookup_key: PriceLookupKey = PriceLookupKey.HOSTED_MONTHLY,
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE,
    licensee_name: str | None = None,
) -> Subscription:
    """An active subscription of ``customer``, renewing in 30 days."""
    async with world.uow() as uow:
        return await uow.get_for(Subscription).create(
            Subscription.new_subscription(
                world.domain_context(),
                commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                customer_ref_id=customer.ref_id,
                stripe_subscription_id=StripeSubscriptionId(stripe_subscription_id),
                channel=price_lookup_key.channel,
                price_lookup_key=price_lookup_key,
                status=status,
                current_period_end=days_from_now(world, 30),
                cancel_at_period_end=False,
                licensee_name=(
                    LicenseeName(licensee_name) if licensee_name is not None else None
                ),
            )
        )


def claims_for(
    subscription: Subscription,
    starts_at: Timestamp,
    ends_at: Timestamp,
    holder_user_ref_id: EntityId | None = None,
) -> LicenseClaims:
    """What a license for a period of ``subscription`` would say.

    A hosted one is for a user: ``holder_user_ref_id``, or user 1 if not given.
    """
    hosted = subscription.channel == LicenseChannel.HOSTED
    return LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=subscription.channel,
        holder_kind=LicenseHolderKind.USER if hosted else LicenseHolderKind.INSTANCE,
        holder_user_ref_id=(holder_user_ref_id or EntityId("1")) if hosted else None,
        seats=LicenseSeats(1 if hosted else 5),
        starts_at=starts_at,
        ends_at=ends_at,
        grace_days=LicenseGraceDays(15),
        licensee_name=subscription.licensee_name,
        licensee_email=None,
    )


async def an_issued_license(
    world: World,
    subscription: Subscription,
    stripe_invoice_id: str = "in_1",
    *,
    start_days: float = 0,
    end_days: float = 30,
    holder_user_ref_id: EntityId | None = None,
) -> IssuedLicense:
    """A license issued for an invoice of ``subscription``, signed with the dev key."""
    claims = claims_for(
        subscription,
        days_from_now(world, start_days),
        days_from_now(world, end_days),
        holder_user_ref_id,
    )
    async with world.uow() as uow:
        return await uow.get_for(IssuedLicense).create(
            IssuedLicense.new_issued_license(
                world.domain_context(),
                commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                subscription_ref_id=subscription.ref_id,
                stripe_invoice_id=StripeInvoiceId(stripe_invoice_id),
                channel=subscription.channel,
                seats=claims.seats,
                starts_at=claims.starts_at,
                ends_at=claims.ends_at,
                token=dev_token(claims),
                jti=claims.jti,
            )
        )
