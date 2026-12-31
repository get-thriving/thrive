"""Tests for the Sqlite based CRM domain repository."""

from jupiter.core.apps.crm.impl.sqlite.domain import SqliteCRMDomainRepository
from jupiter.core.apps.crm.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.domain_repository_is(
        sqlite_world, SqliteCRMDomainRepository
    )


async def test_the_crm_domain_is_loaded(sqlite_world: World) -> None:
    """The one there is, which the migrations made."""
    await repository_checks.the_crm_domain_is_loaded(sqlite_world)


async def test_an_archived_crm_domain_is_not_found(sqlite_world: World) -> None:
    """There is none to sync with."""
    await repository_checks.an_archived_crm_domain_is_not_found(sqlite_world)
