"""Tests for the Sqlite based commerce repositories."""

from jupiter.core.commerce.impl.sqlite_repository import (
    SqliteCommerceDomainRepository,
    SqliteCustomerRepository,
    SqliteIssuedLicenseRepository,
    SqliteStripeEventRepository,
    SqliteSubscriptionRepository,
)
from jupiter.core.commerce.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world,
        SqliteCommerceDomainRepository,
        SqliteCustomerRepository,
        SqliteSubscriptionRepository,
        SqliteIssuedLicenseRepository,
        SqliteStripeEventRepository,
    )


async def test_the_domain_is_there_from_the_start(sqlite_world: World) -> None:
    """The migrations make the one commerce domain."""
    await repository_checks.the_domain_is_there_from_the_start(sqlite_world)


async def test_an_archived_domain_is_not_found(sqlite_world: World) -> None:
    """There is no commerce without its domain."""
    await repository_checks.an_archived_domain_is_not_found(sqlite_world)


async def test_customers_are_found_by_stripe_id_and_by_user(
    sqlite_world: World,
) -> None:
    """Each way of finding one finds it, and an unknown key finds none."""
    await repository_checks.customers_are_found_by_stripe_id_and_by_user(sqlite_world)


async def test_customers_are_found_by_email_whatever_its_case(
    sqlite_world: World,
) -> None:
    """Two purchases under one address are both found, newest first."""
    await repository_checks.customers_are_found_by_email_whatever_its_case(sqlite_world)


async def test_subscriptions_are_found_by_stripe_id_and_by_customer(
    sqlite_world: World,
) -> None:
    """By Stripe's id, and all of a customer's, newest first."""
    await repository_checks.subscriptions_are_found_by_stripe_id_and_by_customer(
        sqlite_world
    )


async def test_issued_licenses_are_found_by_period_subscription_and_invoice(
    sqlite_world: World,
) -> None:
    """By the period they were for, all of a subscription's, and all of an invoice's."""
    await repository_checks.issued_licenses_are_found_by_period_subscription_and_invoice(
        sqlite_world
    )


async def test_processed_events_are_found_by_stripe_id(sqlite_world: World) -> None:
    """An event seen once is found again, a new one is not."""
    await repository_checks.processed_events_are_found_by_stripe_id(sqlite_world)
