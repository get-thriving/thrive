"""Tests for cancelling what a user pays for, when their account closes."""

from typing import Any, cast

from jupiter.core.commerce.service.cancel_user_subscriptions import (
    CancelUserSubscriptionsService,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.testing.commerce_world import (
    CommerceWorld,
    run_in_commerce_world,
)


def test_closing_an_account_cancels_what_the_user_pays_for() -> None:
    async def scenario(w: CommerceWorld) -> None:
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

    run_in_commerce_world(scenario)


def test_cancelling_twice_does_nothing_the_second_time() -> None:
    async def scenario(w: CommerceWorld) -> None:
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

    run_in_commerce_world(scenario)


def test_a_user_who_never_bought_anything_does_not_make_stripe_be_asked() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()

        count = await CancelUserSubscriptionsService(
            cast(Any, w.engine), w.stripe
        ).do_it(user.ref_id)

        assert count == 0
        assert w.stripe.asked_of_stripe == 0

    run_in_commerce_world(scenario)
