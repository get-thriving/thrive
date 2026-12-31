"""What the workspace repository does, on each backend. See ADR 0027."""

import pytest
from jupiter.core.testing.world import World
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import Workspace, WorkspaceNotFoundError
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def repository_is(world: World, repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(Workspace), repository)


async def a_workspace_is_saved_and_loaded(world: World) -> None:
    """What is saved is what comes back, flags included."""
    async with world.uow() as uow:
        workspace = await uow.get_for(Workspace).load_by_id(world.workspace_ref_id)
        renamed = await uow.get_for(Workspace).save(
            workspace.update(
                world.domain_context(),
                name=UpdateAction.change_to(WorkspaceName("Home")),
            )
        )

    async with world.uow() as uow:
        loaded = await uow.get_for(Workspace).load_by_id(world.workspace_ref_id)

    assert loaded == renamed
    assert str(loaded.name) == "Home"
    assert loaded.feature_flags == workspace.feature_flags


async def an_unknown_workspace_is_not_found(world: World) -> None:
    """Loading a workspace that is not there says it is a workspace that is missing."""
    async with world.uow() as uow:
        with pytest.raises(WorkspaceNotFoundError):
            await uow.get_for(Workspace).load_by_id(EntityId("999"))
