"""Tests for the Postgres based aspect repository."""

from jupiter.core.apps.life_plan.impl.postgres_repository import (
    PostgresAspectRepository,
)
from jupiter.core.apps.life_plan.testing import repository_checks
from jupiter.core.testing.world import World


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(postgres_world, PostgresAspectRepository)


async def test_the_root_aspect_is_the_one_with_no_parent(postgres_world: World) -> None:
    """Among all the aspects of the life plan."""
    await repository_checks.the_root_aspect_is_the_one_with_no_parent(postgres_world)


async def test_a_life_plan_with_no_root_aspect_is_not_found(
    postgres_world: World,
) -> None:
    """A life plan that is not there has none."""
    await repository_checks.a_life_plan_with_no_root_aspect_is_not_found(postgres_world)
