"""Tests for the Postgres repository of machine access domains."""

from jupiter.core.machine_access.impl.postgres_repository import (
    PostgresMachineAccessDomainRepository,
)
from jupiter.core.machine_access.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(
        postgres_world, PostgresMachineAccessDomainRepository
    )


async def test_a_domain_is_loaded_by_its_user(postgres_world: World) -> None:
    """Each user has one, and it is found from them."""
    await repository_checks.a_domain_is_loaded_by_its_user(postgres_world)
