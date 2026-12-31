"""Tests for finding a subscription of the user, and no one else's."""

import pytest
from jupiter.core.commerce.service.load_own_subscription import (
    LoadOwnSubscriptionService,
)
from jupiter.core.commerce.sub.subscription.root import (
    Subscription,
    SubscriptionNotFoundError,
)
from jupiter.core.commerce.testing.builders import a_customer, a_subscription
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId


async def _load(world: World, user_ref_id: EntityId, ref_id: EntityId) -> Subscription:
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(user_ref_id)
        return await LoadOwnSubscriptionService().do_it(uow, user, ref_id)


async def test_a_users_own_subscription_is_loaded(world: World) -> None:
    """The customer that is the user owns it."""
    customer = await a_customer(world, user_ref_id=world.user_ref_id)
    subscription = await a_subscription(world, customer)

    assert await _load(world, world.user_ref_id, subscription.ref_id) == subscription


async def test_every_miss_looks_the_same(world: World) -> None:
    """No customer, no such subscription, or someone else's: all "not found"."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))
    adas_customer = await a_customer(world, "cus_A", user_ref_id=world.user_ref_id)
    await a_customer(world, "cus_G", user_ref_id=grace_ref_id)
    adas = await a_subscription(world, adas_customer)
    bob_ref_id, _ = await world.sign_up(EmailAddress("bob@example.com"))

    misses = [
        (bob_ref_id, adas.ref_id),
        (world.user_ref_id, EntityId("999")),
        (grace_ref_id, adas.ref_id),
    ]
    messages = set()
    for user_ref_id, ref_id in misses:
        with pytest.raises(SubscriptionNotFoundError) as error:
            await _load(world, user_ref_id, ref_id)
        messages.add(str(error.value).replace(str(ref_id), "<id>"))

    assert messages == {"Subscription with id <id> not found"}
