"""Tests for the Sqlite based workspace repository."""

from jupiter.core.testing.world import World
from jupiter.core.workspaces.impl.sqlite_repository import SqliteWorkspaceRepository
from jupiter.core.workspaces.testing import repository_checks


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(sqlite_world, SqliteWorkspaceRepository)


async def test_a_workspace_is_saved_and_loaded(sqlite_world: World) -> None:
    """What is saved is what comes back, flags included."""
    await repository_checks.a_workspace_is_saved_and_loaded(sqlite_world)


async def test_an_unknown_workspace_is_not_found(sqlite_world: World) -> None:
    """A missing workspace is a missing workspace."""
    await repository_checks.an_unknown_workspace_is_not_found(sqlite_world)
