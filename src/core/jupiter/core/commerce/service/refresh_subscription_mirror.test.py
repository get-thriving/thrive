"""Tests for bringing the mirror of a subscription up to date with Stripe."""

import dataclasses

import pytest
from jupiter.core.commerce.service.refresh_subscription_mirror import (
    RefreshSubscriptionMirrorService,
)
from jupiter.core.commerce.stripe_origin import StripeOrigin
from jupiter.core.commerce.sub.customer.root import Customer, CustomerRepository
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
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
from jupiter.core.commerce.sub.subscription.subscription_status import (
    SubscriptionStatus,
)
from jupiter.core.commerce.testing.builders import a_customer, days_from_now
from jupiter.core.commerce.testing.commerce_world import FakeStripe
from jupiter.core.commerce.testing.stripe_events import ORIGIN, OTHER_ORIGIN
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.testing.world import MakeWorld, World

_SUB = StripeSubscriptionId("sub_1")
_CUS = StripeCustomerId("cus_1")


def _in_stripe(
    world: World,
    stripe: FakeStripe,
    *,
    price: PriceLookupKey | None = PriceLookupKey.SELFHOSTED_YEARLY,
    origin: StripeOrigin | None = None,
    customer_origin: StripeOrigin | None = None,
    email: str | None = "buyer@example.com",
    name: str | None = "The Buyer",
) -> None:
    stripe.subscriptions[_SUB] = StripeSubscriptionSnapshot(
        subscription_id=_SUB,
        customer_id=_CUS,
        status=SubscriptionStatus.ACTIVE,
        price_lookup_key=price,
        current_period_end=days_from_now(world, 365),
        cancel_at_period_end=False,
        licensee_name=LicenseeName("The Smiths"),
        origin=origin,
    )
    stripe.customers[_CUS] = StripeCustomerSnapshot(
        customer_id=_CUS,
        email=EmailAddress(email) if email else None,
        name=name,
        origin=customer_origin,
    )


async def _refresh(world: World, stripe: FakeStripe) -> Subscription | None:
    return await RefreshSubscriptionMirrorService(
        world.ports.domain_storage_engine, stripe
    ).do_it(world.domain_context(), _SUB)


async def _mirrored(world: World) -> tuple[Customer | None, Subscription | None]:
    async with world.uow() as uow:
        customer = await uow.get(CustomerRepository).find_by_stripe_customer_id(_CUS)
        subscription = await uow.get(
            SubscriptionRepository
        ).find_by_stripe_subscription_id(_SUB)
    return customer, subscription


async def test_a_first_purchase_makes_the_customer_and_the_subscription(
    make_world: MakeWorld,
) -> None:
    """Someone with no account becomes a customer with no user, and both are stamped."""
    stripe = FakeStripe()
    async with make_world(stripe_client=stripe) as world:
        _in_stripe(world, stripe)

        subscription = await _refresh(world, stripe)

        customer, mirrored = await _mirrored(world)
        assert subscription is not None
        assert mirrored == subscription
        assert customer is not None
        assert customer.user_ref_id is None
        assert str(customer.name) == "The Buyer"
        assert subscription.customer_ref_id == customer.ref_id
        assert subscription.channel == LicenseChannel.SELF_HOSTED
        assert subscription.price_lookup_key == PriceLookupKey.SELFHOSTED_YEARLY
        assert str(subscription.licensee_name) == "The Smiths"
        assert stripe.stamped_customers == [_CUS]
        assert stripe.stamped_subscriptions == [_SUB]


async def test_a_later_read_takes_what_stripe_says_now(make_world: MakeWorld) -> None:
    """A plan change and a new address show; the customer keeps their user."""
    stripe = FakeStripe()
    async with make_world(stripe_client=stripe) as world:
        await a_customer(world, "cus_1", user_ref_id=world.user_ref_id)
        _in_stripe(world, stripe, price=PriceLookupKey.HOSTED_MONTHLY, origin=ORIGIN)
        first = await _refresh(world, stripe)
        _in_stripe(
            world,
            stripe,
            price=PriceLookupKey.HOSTED_YEARLY,
            origin=ORIGIN,
            customer_origin=ORIGIN,
            email="new@example.com",
        )
        stripe.subscriptions[_SUB] = dataclasses.replace(
            stripe.subscriptions[_SUB], status=SubscriptionStatus.PAST_DUE
        )

        second = await _refresh(world, stripe)

        customer, _ = await _mirrored(world)
        assert second is not None
        assert first is not None
        assert second.ref_id == first.ref_id
        assert second.price_lookup_key == PriceLookupKey.HOSTED_YEARLY
        assert second.status == SubscriptionStatus.PAST_DUE
        assert customer is not None
        assert customer.user_ref_id == world.user_ref_id
        assert customer.email == EmailAddress("new@example.com")
        assert stripe.stamped_subscriptions == []


async def test_an_unchanged_customer_is_not_written_again(
    make_world: MakeWorld,
) -> None:
    """Nothing changed in Stripe, nothing changes in the mirror."""
    stripe = FakeStripe()
    async with make_world(stripe_client=stripe) as world:
        _in_stripe(world, stripe, origin=ORIGIN, customer_origin=ORIGIN)
        await _refresh(world, stripe)
        before, _ = await _mirrored(world)

        await _refresh(world, stripe)

        after, _ = await _mirrored(world)
        assert before is not None
        assert after is not None
        assert after.version == before.version
        assert stripe.stamped_customers == []


@pytest.mark.parametrize(
    ("origin", "customer_origin", "price"),
    [
        (OTHER_ORIGIN, None, PriceLookupKey.SELFHOSTED_YEARLY),
        (None, OTHER_ORIGIN, PriceLookupKey.SELFHOSTED_YEARLY),
        (None, None, None),
    ],
    ids=[
        "another-deployments-subscription",
        "another-deployments-customer",
        "not-our-price",
    ],
)
async def test_what_is_not_ours_is_left_alone(
    make_world: MakeWorld,
    origin: StripeOrigin | None,
    customer_origin: StripeOrigin | None,
    price: PriceLookupKey | None,
) -> None:
    """Nothing mirrored, nothing stamped."""
    stripe = FakeStripe()
    async with make_world(stripe_client=stripe) as world:
        _in_stripe(
            world, stripe, price=price, origin=origin, customer_origin=customer_origin
        )

        assert await _refresh(world, stripe) is None

        assert await _mirrored(world) == (None, None)
        assert stripe.stamped_customers == []
        assert stripe.stamped_subscriptions == []


async def test_a_failed_stamp_does_not_stop_the_mirroring(
    make_world: MakeWorld,
) -> None:
    """The stamp is a note for people; the sync tries it again."""
    stripe = FakeStripe()
    stripe.stamp_fails = True
    async with make_world(stripe_client=stripe) as world:
        _in_stripe(world, stripe)

        subscription = await _refresh(world, stripe)

        assert subscription is not None
        customer, _ = await _mirrored(world)
        assert customer is not None
