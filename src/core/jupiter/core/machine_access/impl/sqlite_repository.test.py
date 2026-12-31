"""Tests for the Sqlite repository of machine access domains."""

from jupiter.core.machine_access.impl.sqlite_repository import (
    SqliteMachineAccessDomainRepository,
)
from jupiter.core.machine_access.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(
        sqlite_world, SqliteMachineAccessDomainRepository
    )


async def test_a_domain_is_loaded_by_its_user(sqlite_world: World) -> None:
    """Each user has one, and it is found from them."""
    await repository_checks.a_domain_is_loaded_by_its_user(sqlite_world)
