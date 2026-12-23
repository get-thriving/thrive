"""Tests for the Sqlite based user workspace link repository."""

from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.impl.sqlite_repository import (
    SqliteUserWorkspaceLinkRepository,
)
from jupiter.core.user_workspace_link.testing import repository_checks


async def test_is_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands it out."""
    await repository_checks.repository_is(
        sqlite_world, SqliteUserWorkspaceLinkRepository
    )


async def test_a_link_is_loaded_by_its_user(sqlite_world: World) -> None:
    """Each user with a workspace has one, and it names their workspace."""
    await repository_checks.a_link_is_loaded_by_its_user(sqlite_world)


async def test_a_user_with_no_workspace_has_no_link(sqlite_world: World) -> None:
    """Signed up but not past the workspace step: nothing to find."""
    await repository_checks.a_user_with_no_workspace_has_no_link(sqlite_world)


async def test_a_link_is_loaded_by_its_workspace(sqlite_world: World) -> None:
    """And the workspace names its one user."""
    await repository_checks.a_link_is_loaded_by_its_workspace(sqlite_world)
