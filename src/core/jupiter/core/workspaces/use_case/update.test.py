"""Tests for renaming the workspace of the user signed in."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.use_case.update import (
    WorkspaceUpdateArgs,
    WorkspaceUpdateUseCase,
)
from jupiter.framework.update_action import UpdateAction


async def test_renames_the_workspace(world: World) -> None:
    """The new name is saved."""
    result = await world.execute(
        WorkspaceUpdateUseCase,
        WorkspaceUpdateArgs(name=UpdateAction.change_to(WorkspaceName("Home"))),
    )

    assert str(result.updated_workspace.name) == "Home"
    assert (await world.workspace()) == result.updated_workspace


async def test_doing_nothing_keeps_the_name(world: World) -> None:
    """No change asked, none made."""
    result = await world.execute(
        WorkspaceUpdateUseCase, WorkspaceUpdateArgs(name=UpdateAction.do_nothing())
    )

    assert str(result.updated_workspace.name) == "Work"


async def test_renames_only_the_users_own(world: World) -> None:
    """Grace's rename leaves Ada's workspace alone."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))

    await world.execute(
        WorkspaceUpdateUseCase,
        WorkspaceUpdateArgs(name=UpdateAction.change_to(WorkspaceName("Grace's"))),
        as_user=grace_ref_id,
    )

    assert str((await world.workspace()).name) == "Work"
