"""Tests for a test making the user a customer on a Stripe test clock."""

from jupiter.core.backend_blend import JupiterCommerceBackend
from jupiter.core.commerce.testing.commerce_world import FakeStripe
from jupiter.core.env import Env
from jupiter.core.test_helper.use_case.create_test_clock_customer import (
    CreateTestClockCustomerArgs,
    CreateTestClockCustomerUseCase,
)
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.world import MakeWorld


async def test_the_customer_is_made_on_the_clock(make_world: MakeWorld) -> None:
    """Once: asking again gives the customer the user already is."""
    stripe = FakeStripe()
    async with make_world(
        global_properties=make_global_properties(
            commerce_backend=JupiterCommerceBackend.STRIPE
        ),
        stripe_client=stripe,
    ) as world:
        first = await world.execute(
            CreateTestClockCustomerUseCase,
            CreateTestClockCustomerArgs(test_clock_id="clock_1"),
        )
        again = await world.execute(
            CreateTestClockCustomerUseCase,
            CreateTestClockCustomerArgs(test_clock_id="clock_2"),
        )

    assert again.stripe_customer_id == first.stripe_customer_id
    assert stripe.customer_test_clocks == ["clock_1"]
    [(email, _, user_ref_id)] = stripe.created_customers
    assert email == "ada@example.com"
    assert user_ref_id == world.user_ref_id


def test_is_only_against_stripe_and_not_in_production() -> None:
    """Test clocks are in a Stripe sandbox."""
    assert CreateTestClockCustomerUseCase.get_excluded_globally() == [Env.PRODUCTION]
    assert CreateTestClockCustomerUseCase.get_only_for_globally() == [
        JupiterCommerceBackend.STRIPE
    ]
