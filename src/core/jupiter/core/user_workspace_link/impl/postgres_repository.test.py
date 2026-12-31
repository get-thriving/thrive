"""Tests for the Postgres based user workspace link repository."""

from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.impl.postgres_repository import (
    PostgresUserWorkspaceLinkRepository,
)
from jupiter.core.user_workspace_link.testing import repository_checks


async def test_is_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands it out."""
    await repository_checks.repository_is(
        postgres_world, PostgresUserWorkspaceLinkRepository
    )


async def test_a_link_is_loaded_by_its_user(postgres_world: World) -> None:
    """Each user with a workspace has one, and it names their workspace."""
    await repository_checks.a_link_is_loaded_by_its_user(postgres_world)


async def test_a_user_with_no_workspace_has_no_link(postgres_world: World) -> None:
    """Signed up but not past the workspace step: nothing to find."""
    await repository_checks.a_user_with_no_workspace_has_no_link(postgres_world)


async def test_a_link_is_loaded_by_its_workspace(postgres_world: World) -> None:
    """And the workspace names its one user."""
    await repository_checks.a_link_is_loaded_by_its_workspace(postgres_world)
