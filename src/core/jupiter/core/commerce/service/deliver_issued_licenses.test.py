"""Tests for emailing a self-hosted buyer the licenses waiting for them."""

import pytest
from jupiter.core.commerce.service.deliver_issued_licenses import (
    DeliverIssuedLicensesService,
)
from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey
from jupiter.core.commerce.sub.subscription.root import Subscription
from jupiter.core.commerce.testing.builders import (
    a_customer,
    a_subscription,
    an_issued_license,
)
from jupiter.core.commerce.testing.commerce_world import FakeEmailSender, FakeStripe
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World


async def _self_hosted(
    world: World, email: str | None = "buyer@example.com"
) -> Subscription:
    return await a_subscription(
        world,
        await a_customer(world, email=email),
        price_lookup_key=PriceLookupKey.SELFHOSTED_YEARLY,
        licensee_name="The Smiths",
    )


async def _deliver(
    world: World, subscription: Subscription, sender: object = None
) -> int:
    return await DeliverIssuedLicensesService(
        world.ports.domain_storage_engine,
        sender or world.email_sender,  # type: ignore[arg-type]
        FakeStripe(),
    ).do_it(world.domain_context(), subscription)


async def _emailed(world: World, issued: IssuedLicense) -> bool:
    async with world.uow() as uow:
        again = await uow.get_for(IssuedLicense).load_by_id(issued.ref_id)
    return again.last_emailed_at is not None


async def test_a_new_license_is_emailed_once(world: World) -> None:
    """Sent with its file, marked, and not sent again."""
    subscription = await _self_hosted(world)
    issued = await an_issued_license(world, subscription)

    assert await _deliver(world, subscription) == 1
    assert await _deliver(world, subscription) == 0

    (message,) = world.email_sender.messages_to(EmailAddress("buyer@example.com"))
    assert "The Smiths" in message.html_body
    assert message.attachments[0].text == str(issued.token)
    assert await _emailed(world, issued)


async def test_of_several_waiting_only_the_latest_is_sent(world: World) -> None:
    """The one that counts goes, and all are marked."""
    subscription = await _self_hosted(world)
    older = await an_issued_license(world, subscription, "in_1", end_days=30)
    newer = await an_issued_license(
        world, subscription, "in_2", start_days=30, end_days=60
    )

    assert await _deliver(world, subscription) == 1

    (message,) = world.email_sender.messages
    assert message.attachments[0].text == str(newer.token)
    assert await _emailed(world, older)
    assert await _emailed(world, newer)


async def test_a_revoked_license_is_not_sent(world: World) -> None:
    """A refunded period has nothing to deliver."""
    subscription = await _self_hosted(world)
    issued = await an_issued_license(world, subscription)
    async with world.uow() as uow:
        await uow.get_for(IssuedLicense).save(issued.revoke(world.domain_context()))

    assert await _deliver(world, subscription) == 0
    assert world.email_sender.messages == []


async def test_a_hosted_license_is_installed_not_emailed(world: World) -> None:
    """Hosted subscriptions are left alone."""
    subscription = await a_subscription(
        world, await a_customer(world, user_ref_id=world.user_ref_id)
    )
    issued = await an_issued_license(world, subscription)

    assert await _deliver(world, subscription) == 0
    assert not await _emailed(world, issued)


async def test_a_buyer_with_no_address_cannot_be_sent_anything(world: World) -> None:
    """Nothing is sent, and it stays waiting."""
    subscription = await _self_hosted(world, email=None)
    issued = await an_issued_license(world, subscription)

    assert await _deliver(world, subscription) == 0
    assert not await _emailed(world, issued)


async def test_a_failed_email_leaves_the_license_waiting(world: World) -> None:
    """Nothing is marked, so the next reconciliation tries again."""
    subscription = await _self_hosted(world)
    issued = await an_issued_license(world, subscription)
    sender = FakeEmailSender()
    sender.failing = True

    with pytest.raises(RuntimeError, match="down"):
        await _deliver(world, subscription, sender)

    assert not await _emailed(world, issued)
    assert await _deliver(world, subscription) == 1
