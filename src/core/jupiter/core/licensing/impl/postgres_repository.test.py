"""Tests for the Postgres based license domain and license repositories."""

from jupiter.core.licensing.impl.postgres_repository import (
    PostgresLicenseDomainRepository,
    PostgresLicenseRepository,
)
from jupiter.core.licensing.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world, PostgresLicenseDomainRepository, PostgresLicenseRepository
    )


async def test_a_domain_is_loaded_by_its_user(postgres_world: World) -> None:
    """Each user has one, and it is found from them."""
    await repository_checks.a_domain_is_loaded_by_its_user(postgres_world)


async def test_licenses_are_found_by_holder_and_domain(postgres_world: World) -> None:
    """The first user has their own and the instance's; a later one only their own."""
    await repository_checks.licenses_are_found_by_holder_and_domain(postgres_world)


async def test_superseded_and_archived_licenses_are_left_out(
    postgres_world: World,
) -> None:
    """`only_active` drops the superseded, and the archived are never found."""
    await repository_checks.superseded_and_archived_licenses_are_left_out(
        postgres_world
    )


async def test_a_license_is_found_by_its_jti(postgres_world: World) -> None:
    """The jti ties an installed license to what was issued."""
    await repository_checks.a_license_is_found_by_its_jti(postgres_world)
