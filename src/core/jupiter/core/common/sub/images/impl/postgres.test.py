"""Tests for the Postgres repositories of the images domain."""

from jupiter.core.common.sub.images.impl.postgres import PostgresImageDomainRepository
from jupiter.core.common.sub.images.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(postgres_world, PostgresImageDomainRepository)


async def test_the_image_domain_is_loaded(postgres_world: World) -> None:
    """The one the migrations made."""
    await repository_checks.the_image_domain_is_loaded(postgres_world)


async def test_an_archived_image_domain_is_not_loaded(postgres_world: World) -> None:
    """It is the one there is."""
    await repository_checks.an_archived_image_domain_is_not_loaded(postgres_world)
