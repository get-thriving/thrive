"""Tests for loading the workspace of the user signed in."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.workspaces.use_case.load import (
    WorkspaceLoadArgs,
    WorkspaceLoadUseCase,
)


async def test_loads_the_users_workspace(world: World) -> None:
    """It is the one made at sign-up."""
    result = await world.execute(WorkspaceLoadUseCase, WorkspaceLoadArgs())

    assert result.workspace == await world.workspace()


async def test_each_user_gets_their_own(world: World) -> None:
    """Grace sees Grace's."""
    grace_ref_id, grace_workspace_ref_id = await world.sign_up(
        EmailAddress("grace@example.com")
    )

    result = await world.execute(
        WorkspaceLoadUseCase, WorkspaceLoadArgs(), as_user=grace_ref_id
    )

    assert result.workspace.ref_id == grace_workspace_ref_id
