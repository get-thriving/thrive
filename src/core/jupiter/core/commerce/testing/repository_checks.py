"""What the commerce repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.commerce.domain import (
    THE_COMMERCE_DOMAIN_REF_ID,
    CommerceDomain,
    CommerceDomainNotFoundError,
    CommerceDomainRepository,
)
from jupiter.core.commerce.sub.customer.root import Customer, CustomerRepository
from jupiter.core.commerce.sub.customer.stripe_customer_id import StripeCustomerId
from jupiter.core.commerce.sub.issued_license.root import (
    IssuedLicense,
    IssuedLicenseRepository,
)
from jupiter.core.commerce.sub.issued_license.stripe_invoice_id import StripeInvoiceId
from jupiter.core.commerce.sub.stripe_event.root import (
    StripeEvent,
    StripeEventRepository,
)
from jupiter.core.commerce.sub.stripe_event.stripe_event_id import StripeEventId
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.commerce.sub.subscription.root import (
    Subscription,
    SubscriptionRepository,
)
from jupiter.core.commerce.sub.subscription.stripe_subscription_id import (
    StripeSubscriptionId,
)
from jupiter.core.commerce.testing.builders import (
    a_customer,
    a_subscription,
    an_issued_license,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def repositories_are(world: World, *repositories: type) -> None:
    """The storage hands out the repositories of its backend, in entity order."""
    entities = (CommerceDomain, Customer, Subscription, IssuedLicense, StripeEvent)
    async with world.uow() as uow:
        for entity, repository in zip(entities, repositories, strict=True):
            assert isinstance(uow.get_for(entity), repository)


async def the_domain_is_there_from_the_start(world: World) -> None:
    """The migrations make the one commerce domain."""
    async with world.uow() as uow:
        domain = await uow.get(CommerceDomainRepository).load_the_commerce_domain()

    assert domain.ref_id == THE_COMMERCE_DOMAIN_REF_ID


async def an_archived_domain_is_not_found(world: World) -> None:
    """There is no commerce without its domain."""
    async with world.uow() as uow:
        domains = uow.get(CommerceDomainRepository)
        domain = await domains.load_the_commerce_domain()
        await domains.save(
            domain.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    async with world.uow() as uow:
        with pytest.raises(CommerceDomainNotFoundError):
            await uow.get(CommerceDomainRepository).load_the_commerce_domain()


async def customers_are_found_by_stripe_id_and_by_user(world: World) -> None:
    """Each way of finding one finds it, and an unknown key finds none."""
    customer = await a_customer(world, "cus_A", user_ref_id=world.user_ref_id)

    async with world.uow() as uow:
        customers = uow.get(CustomerRepository)
        by_stripe = await customers.find_by_stripe_customer_id(
            StripeCustomerId("cus_A")
        )
        by_user = await customers.find_by_user_ref_id(world.user_ref_id)
        no_stripe = await customers.find_by_stripe_customer_id(
            StripeCustomerId("cus_B")
        )
        no_user = await customers.find_by_user_ref_id(EntityId("999"))

    assert by_stripe == customer
    assert by_user == customer
    assert no_stripe is None
    assert no_user is None


async def customers_are_found_by_email_whatever_its_case(world: World) -> None:
    """Two purchases under one address are both found, newest first."""
    older = await a_customer(world, "cus_A", email="Buyer@Example.com")
    newer = await a_customer(world, "cus_B", email="buyer@example.com")
    await a_customer(world, "cus_C", email="someone@example.com")
    await a_customer(world, "cus_D", email=None)

    async with world.uow() as uow:
        found = await uow.get(CustomerRepository).find_all_by_email(
            EmailAddress("BUYER@example.com")
        )

    assert [c.ref_id for c in found] == [newer.ref_id, older.ref_id]


async def subscriptions_are_found_by_stripe_id_and_by_customer(world: World) -> None:
    """By Stripe's id, and all of a customer's, newest first."""
    customer = await a_customer(world, "cus_A")
    other = await a_customer(world, "cus_B")
    first = await a_subscription(world, customer, "sub_1")
    second = await a_subscription(world, customer, "sub_2")
    await a_subscription(world, other, "sub_3")

    async with world.uow() as uow:
        subscriptions = uow.get(SubscriptionRepository)
        by_stripe = await subscriptions.find_by_stripe_subscription_id(
            StripeSubscriptionId("sub_2")
        )
        unknown = await subscriptions.find_by_stripe_subscription_id(
            StripeSubscriptionId("sub_9")
        )
        of_customer = await subscriptions.find_all_for_customer(customer.ref_id)

    assert by_stripe == second
    assert unknown is None
    assert [s.ref_id for s in of_customer] == [second.ref_id, first.ref_id]


async def issued_licenses_are_found_by_period_subscription_and_invoice(
    world: World,
) -> None:
    """By the period they were for, all of a subscription's, and all of an invoice's."""
    customer = await a_customer(world)
    one = await a_subscription(world, customer, "sub_1")
    two = await a_subscription(world, customer, "sub_2")
    first = await an_issued_license(world, one, "in_1", start_days=0, end_days=30)
    second = await an_issued_license(world, one, "in_2", start_days=30, end_days=60)
    shared = await an_issued_license(world, two, "in_1")

    async with world.uow() as uow:
        issued = uow.get(IssuedLicenseRepository)
        by_period = await issued.find_by_subscription_and_invoice(
            one.ref_id, StripeInvoiceId("in_2")
        )
        no_period = await issued.find_by_subscription_and_invoice(
            two.ref_id, StripeInvoiceId("in_2")
        )
        of_subscription = await issued.find_all_for_subscription(one.ref_id)
        of_invoice = await issued.find_all_for_stripe_invoice(StripeInvoiceId("in_1"))

    assert by_period == second
    assert no_period is None
    assert [i.ref_id for i in of_subscription] == [second.ref_id, first.ref_id]
    assert {i.ref_id for i in of_invoice} == {first.ref_id, shared.ref_id}


async def processed_events_are_found_by_stripe_id(world: World) -> None:
    """An event seen once is found again, a new one is not."""
    async with world.uow() as uow:
        event = await uow.get_for(StripeEvent).create(
            StripeEvent.new_stripe_event(
                world.domain_context(),
                commerce_domain_ref_id=THE_COMMERCE_DOMAIN_REF_ID,
                stripe_event_id=StripeEventId("evt_1"),
                event_type=StripeEventType.INVOICE_PAID,
            )
        )

    async with world.uow() as uow:
        events = uow.get(StripeEventRepository)
        seen = await events.find_by_stripe_event_id(StripeEventId("evt_1"))
        new = await events.find_by_stripe_event_id(StripeEventId("evt_2"))

    assert seen == event
    assert new is None
