"""Tests for a test removing its user and their workspace."""

import pytest
from jupiter.core.apps.initiatives.testing.measures import one_measure_of_each_kind
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.env import Env
from jupiter.core.test_helper.use_case.remove_all import (
    RemoveAllArgs,
    RemoveAllUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_the_user_and_their_workspace_are_gone(world: World) -> None:
    """With what was in it."""
    await a_todo(world)
    await one_measure_of_each_kind(world)

    await world.execute(RemoveAllUseCase, RemoveAllArgs())

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(User).load_by_id(world.user_ref_id, allow_archived=True)
    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError):
            await uow.get_for(Workspace).load_by_id(
                world.workspace_ref_id, allow_archived=True
            )


async def test_other_users_stay_and_work_on(world: World) -> None:
    """And someone new can still sign up."""
    bob = await another_user(world, "Bob")
    bobs_workspace = await workspace_of(world, bob)

    await world.execute(RemoveAllUseCase, RemoveAllArgs())

    async with world.uow() as uow:
        assert (await uow.get_for(User).load_by_id(bob)).ref_id == bob
        assert (await uow.get_for(Workspace).load_by_id(bobs_workspace)) is not None
    await a_todo(world, "Bob's", as_user=bob)
    carol = await another_user(world, "Carol", "carol@example.com")
    await a_todo(world, "Carol's", as_user=carol)


def test_is_not_in_production() -> None:
    """It is for tests."""
    assert RemoveAllUseCase.get_excluded_globally() == [Env.PRODUCTION]
