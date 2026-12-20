"""Tests for making sure a user is a customer, in Stripe and in the mirror."""

import pytest
from jupiter.core.commerce.service.ensure_user_customer import EnsureUserCustomerService
from jupiter.core.commerce.sub.customer.root import (
    Customer,
    CustomerAlreadyExistsError,
    CustomerRepository,
)
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.testing.builders import a_customer
from jupiter.core.commerce.testing.commerce_world import FakeStripe
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import MakeWorld, World
from jupiter.framework.base.entity_id import EntityId


async def _ensure(world: World, stripe: FakeStripe) -> Customer:
    return await EnsureUserCustomerService(
        world.ports.domain_storage_engine, stripe
    ).do_it(world.domain_context(), await world.user())


async def test_a_user_becomes_a_customer_once(make_world: MakeWorld) -> None:
    """Made in Stripe and mirrored the first time, found after that."""
    stripe = FakeStripe()
    async with make_world(stripe_client=stripe) as world:
        first = await _ensure(world, stripe)
        second = await _ensure(world, stripe)

        assert first == second
        assert first.user_ref_id == world.user_ref_id
        assert first.email == EmailAddress("ada@example.com")
        assert str(first.name) == "Ada"
        assert first.stripe_customer_id == StripeCustomerId("cus_Made1")
        assert stripe.created_customers == [
            ("ada@example.com", "Ada", world.user_ref_id)
        ]


class _RacedStripe(FakeStripe):
    """While Stripe makes the customer, another request mirrors one for the user."""

    world: World

    async def create_customer(
        self,
        email: EmailAddress,
        name: str,
        user_ref_id: EntityId,
        test_clock_id: str | None = None,
    ) -> StripeCustomerId:
        await a_customer(self.world, "cus_Other", user_ref_id=user_ref_id)
        return await super().create_customer(email, name, user_ref_id, test_clock_id)


async def test_when_two_requests_race_the_first_customer_is_kept(
    make_world: MakeWorld,
) -> None:
    """The other request's customer wins, and only it is in the mirror."""
    stripe = _RacedStripe()
    async with make_world(stripe_client=stripe) as world:
        stripe.world = world

        customer = await _ensure(world, stripe)

        assert customer.stripe_customer_id == StripeCustomerId("cus_Other")
        async with world.uow() as uow:
            assert (
                await uow.get(CustomerRepository).find_by_stripe_customer_id(
                    StripeCustomerId("cus_Made1")
                )
                is None
            )


async def test_a_clash_that_is_not_the_users_is_raised(make_world: MakeWorld) -> None:
    """Stripe handing out an id the mirror has for someone else is a real error."""
    stripe = FakeStripe()
    async with make_world(stripe_client=stripe) as world:
        await a_customer(world, "cus_Made1")

        with pytest.raises(CustomerAlreadyExistsError):
            await _ensure(world, stripe)
