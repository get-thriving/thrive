"""Tests for a test removing every user and workspace of an instance."""

import pytest
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.env import Env
from jupiter.core.test_helper.use_case.nuke_all import NukeAllArgs, NukeAllUseCase
from jupiter.core.testing.bare_use_case import bare_use_case
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.world import AS_GUEST, MakeWorld, World
from jupiter.core.user_workspace_link.user_workspace_link import UserWorkspaceLink
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.global_properties import UnavailableGloballyError


async def test_everyone_and_every_workspace_is_gone(world: World) -> None:
    """Asked by no one in particular."""
    await another_user(world, "Bob")

    await world.execute(NukeAllUseCase, NukeAllArgs(), as_user=AS_GUEST)

    async with world.uow() as uow:
        assert await uow.get_for(User).find_all(allow_archived=True) == []
        assert await uow.get_for(Workspace).find_all(allow_archived=True) == []
        assert await uow.get_for(UserWorkspaceLink).find_all(allow_archived=True) == []


async def test_someone_can_sign_up_after(world: World) -> None:
    """On an instance as empty as a new one."""
    await world.execute(NukeAllUseCase, NukeAllArgs(), as_user=AS_GUEST)

    carol = await another_user(world, "Carol", "carol@example.com")

    async with world.uow() as uow:
        assert [u.ref_id for u in await uow.get_for(User).find_all()] == [carol]


def test_is_only_on_a_local_instance() -> None:
    """Anyone may call it, and a staging instance is reachable by anyone."""
    assert NukeAllUseCase.get_excluded_globally() == [Env.PRODUCTION, Env.STAGING]


async def test_refuses_on_a_staging_instance(make_world: MakeWorld) -> None:
    """Even if it is wired in there."""
    async with make_world(
        global_properties=make_global_properties(env=Env.STAGING)
    ) as world:
        with pytest.raises(UnavailableGloballyError):
            await world.execute(NukeAllUseCase, NukeAllArgs(), as_user=AS_GUEST)


async def test_checks_for_a_local_instance_itself_too() -> None:
    """Should what it is offered in ever change, it still removes nothing."""
    use_case = bare_use_case(
        NukeAllUseCase,
        _global_properties=make_global_properties(env=Env.STAGING),
    )

    with pytest.raises(Exception, match="only allowed on a local instance"):
        await use_case._execute(None, None, NukeAllArgs())
