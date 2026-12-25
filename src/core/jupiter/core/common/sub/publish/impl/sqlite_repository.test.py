"""Tests for the Sqlite repository of published entities."""

from jupiter.core.common.sub.publish.impl.sqlite_repository import (
    SqlitePublishEntityRepository,
)
from jupiter.core.common.sub.publish.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(sqlite_world, SqlitePublishEntityRepository)


async def test_a_published_entity_is_loaded_by_its_owner(sqlite_world: World) -> None:
    """Archived ones only when asked for."""
    await repository_checks.a_published_entity_is_loaded_by_its_owner(sqlite_world)


async def test_a_published_entity_is_loaded_by_its_external_id(
    sqlite_world: World,
) -> None:
    """Which is how the public pages find it."""
    await repository_checks.a_published_entity_is_loaded_by_its_external_id(
        sqlite_world
    )


async def test_an_entity_is_published_once(sqlite_world: World) -> None:
    """A second publish entity for the same owner is refused."""
    await repository_checks.an_entity_is_published_once(sqlite_world)
