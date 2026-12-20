"""Tests for the Sqlite based aspect repository."""

from jupiter.core.apps.life_plan.impl.sqlite_repository import SqliteAspectRepository
from jupiter.core.apps.life_plan.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(sqlite_world, SqliteAspectRepository)


async def test_the_root_aspect_is_the_one_with_no_parent(sqlite_world: World) -> None:
    """Among all the aspects of the life plan."""
    await repository_checks.the_root_aspect_is_the_one_with_no_parent(sqlite_world)


async def test_a_life_plan_with_no_root_aspect_is_not_found(
    sqlite_world: World,
) -> None:
    """A life plan that is not there has none."""
    await repository_checks.a_life_plan_with_no_root_aspect_is_not_found(sqlite_world)
