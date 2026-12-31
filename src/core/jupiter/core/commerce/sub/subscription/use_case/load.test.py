"""Tests for a user loading one of their subscriptions."""

import pytest
from jupiter.core.commerce.sub.subscription.root import SubscriptionNotFoundError
from jupiter.core.commerce.sub.subscription.use_case.load import (
    SubscriptionLoadArgs,
    SubscriptionLoadUseCase,
)
from jupiter.core.commerce.testing.commerce_world import (
    CommerceWorld,
    invoice,
    run_in_commerce_world,
)
from jupiter.core.commerce.testing.runners import read_as
from jupiter.framework.base.entity_id import EntityId


def test_a_subscription_and_its_invoices_load_for_their_owner() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        subscription = await w.subscription(await w.customer(user))
        w.stripe.invoices = [invoice(1, 0, 30)]
        issued = (await w.reconcile(subscription))[0]

        loaded = await read_as(
            w,
            SubscriptionLoadUseCase,
            user,
            SubscriptionLoadArgs(ref_id=subscription.ref_id),
        )

        assert loaded.subscription.ref_id == subscription.ref_id
        assert [found.ref_id for found in loaded.invoices] == [issued.ref_id]

    run_in_commerce_world(scenario)


def test_someone_elses_subscription_is_not_found() -> None:
    async def scenario(w: CommerceWorld) -> None:
        owner = await w.user()
        stranger = await w.user()
        subscription = await w.subscription(await w.customer(owner))
        w.stripe.invoices = [invoice(1, 0, 30)]
        await w.reconcile(subscription)
        # A user who has no customer at all gets the same answer.
        await w.customer(stranger)

        with pytest.raises(SubscriptionNotFoundError):
            await read_as(
                w,
                SubscriptionLoadUseCase,
                stranger,
                SubscriptionLoadArgs(ref_id=subscription.ref_id),
            )

    run_in_commerce_world(scenario)


def test_a_subscription_that_does_not_exist_is_not_found_either() -> None:
    async def scenario(w: CommerceWorld) -> None:
        user = await w.user()
        await w.customer(user)

        with pytest.raises(SubscriptionNotFoundError):
            await read_as(
                w,
                SubscriptionLoadUseCase,
                user,
                SubscriptionLoadArgs(ref_id=EntityId("999")),
            )

    run_in_commerce_world(scenario)
