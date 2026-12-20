"""Tests for the Postgres based CRM domain repository."""

from jupiter.core.apps.crm.impl.postgres.domain import PostgresCRMDomainRepository
from jupiter.core.apps.crm.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.domain_repository_is(
        postgres_world, PostgresCRMDomainRepository
    )


async def test_the_crm_domain_is_loaded(postgres_world: World) -> None:
    """The one there is, which the migrations made."""
    await repository_checks.the_crm_domain_is_loaded(postgres_world)


async def test_an_archived_crm_domain_is_not_found(postgres_world: World) -> None:
    """There is none to sync with."""
    await repository_checks.an_archived_crm_domain_is_not_found(postgres_world)
