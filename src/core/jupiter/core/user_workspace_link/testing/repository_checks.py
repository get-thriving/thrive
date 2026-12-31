"""What the user workspace link repository does, on each backend. See ADR 0027."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLink,
    UserWorkspaceLinkNotFoundError,
    UserWorkspaceLinkRepository,
)
from jupiter.framework.base.entity_id import EntityId


async def repository_is(world: World, repository: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(UserWorkspaceLink), repository)


async def a_link_is_loaded_by_its_user(world: World) -> None:
    """Each user with a workspace has one, and it names their workspace."""
    grace_ref_id, grace_workspace_ref_id = await world.sign_up(
        EmailAddress("grace@example.com"), name="Grace"
    )

    async with world.uow() as uow:
        ada = await uow.get(UserWorkspaceLinkRepository).load_by_user(world.user_ref_id)
        grace = await uow.get(UserWorkspaceLinkRepository).load_by_user(grace_ref_id)

    assert ada.workspace_ref_id == world.workspace_ref_id
    assert grace.user_ref_id == grace_ref_id
    assert grace.workspace_ref_id == grace_workspace_ref_id


async def a_user_with_no_workspace_has_no_link(world: World) -> None:
    """Signed up but not past the workspace step: nothing to find."""
    bob_ref_id = await world.sign_up_without_a_workspace(
        EmailAddress("bob@example.com"), name="Bob"
    )

    async with world.uow() as uow:
        for user_ref_id in (bob_ref_id, EntityId("999")):
            with pytest.raises(UserWorkspaceLinkNotFoundError):
                await uow.get(UserWorkspaceLinkRepository).load_by_user(user_ref_id)


async def a_link_is_loaded_by_its_workspace(world: World) -> None:
    """And the workspace names its one user."""
    grace_ref_id, grace_workspace_ref_id = await world.sign_up(
        EmailAddress("grace@example.com"), name="Grace"
    )

    async with world.uow() as uow:
        repository = uow.get(UserWorkspaceLinkRepository)
        ada = await repository.load_by_workspace(world.workspace_ref_id)
        grace = await repository.load_by_workspace(grace_workspace_ref_id)
        with pytest.raises(UserWorkspaceLinkNotFoundError):
            await repository.load_by_workspace(EntityId("999"))

    assert ada.user_ref_id == world.user_ref_id
    assert grace.user_ref_id == grace_ref_id
