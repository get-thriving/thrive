"""Tests for the Postgres based workspace repository."""

from jupiter.core.testing.world import World
from jupiter.core.workspaces.impl.postgres_repository import PostgresWorkspaceRepository
from jupiter.core.workspaces.testing import repository_checks


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(postgres_world, PostgresWorkspaceRepository)


async def test_a_workspace_is_saved_and_loaded(postgres_world: World) -> None:
    """What is saved is what comes back, flags included."""
    await repository_checks.a_workspace_is_saved_and_loaded(postgres_world)


async def test_an_unknown_workspace_is_not_found(postgres_world: World) -> None:
    """A missing workspace is a missing workspace."""
    await repository_checks.an_unknown_workspace_is_not_found(postgres_world)
