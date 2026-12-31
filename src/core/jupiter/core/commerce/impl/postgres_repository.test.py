"""Tests for the Postgres based commerce repositories."""

from jupiter.core.commerce.impl.postgres_repository import (
    PostgresCommerceDomainRepository,
    PostgresCustomerRepository,
    PostgresIssuedLicenseRepository,
    PostgresStripeEventRepository,
    PostgresSubscriptionRepository,
)
from jupiter.core.commerce.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world,
        PostgresCommerceDomainRepository,
        PostgresCustomerRepository,
        PostgresSubscriptionRepository,
        PostgresIssuedLicenseRepository,
        PostgresStripeEventRepository,
    )


async def test_the_domain_is_there_from_the_start(postgres_world: World) -> None:
    """The migrations make the one commerce domain."""
    await repository_checks.the_domain_is_there_from_the_start(postgres_world)


async def test_an_archived_domain_is_not_found(postgres_world: World) -> None:
    """There is no commerce without its domain."""
    await repository_checks.an_archived_domain_is_not_found(postgres_world)


async def test_customers_are_found_by_stripe_id_and_by_user(
    postgres_world: World,
) -> None:
    """Each way of finding one finds it, and an unknown key finds none."""
    await repository_checks.customers_are_found_by_stripe_id_and_by_user(postgres_world)


async def test_customers_are_found_by_email_whatever_its_case(
    postgres_world: World,
) -> None:
    """Two purchases under one address are both found, newest first."""
    await repository_checks.customers_are_found_by_email_whatever_its_case(
        postgres_world
    )


async def test_subscriptions_are_found_by_stripe_id_and_by_customer(
    postgres_world: World,
) -> None:
    """By Stripe's id, and all of a customer's, newest first."""
    await repository_checks.subscriptions_are_found_by_stripe_id_and_by_customer(
        postgres_world
    )


async def test_issued_licenses_are_found_by_period_subscription_and_invoice(
    postgres_world: World,
) -> None:
    """By the period they were for, all of a subscription's, and all of an invoice's."""
    await repository_checks.issued_licenses_are_found_by_period_subscription_and_invoice(
        postgres_world
    )


async def test_processed_events_are_found_by_stripe_id(postgres_world: World) -> None:
    """An event seen once is found again, a new one is not."""
    await repository_checks.processed_events_are_found_by_stripe_id(postgres_world)
