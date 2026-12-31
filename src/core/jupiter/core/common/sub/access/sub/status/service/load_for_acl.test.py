"""Tests for loading an entity a user has access to."""

import pytest
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.sub.status.service.load_for_acl import (
    LoadForAclService,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World, ref_id: EntityId, user: EntityId, level: AccessLevel
) -> TodoTask:
    async with world.uow() as uow:
        return await LoadForAclService().do_it(uow, TodoTask, ref_id, user, level)


async def test_a_user_with_access_loads_the_entity(world: World) -> None:
    """The owner, or someone it is shared with."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)

    anns = await _load(world, todo.ref_id, world.user_ref_id, AccessLevel.OWNER)
    bobs = await _load(world, todo.ref_id, bob, AccessLevel.READER)

    assert anns.ref_id == bobs.ref_id == todo.ref_id


async def test_a_user_without_access_does_not(world: World) -> None:
    """Even if it is there."""
    bob = await another_user(world)
    todo = await a_todo(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, todo.ref_id, bob, AccessLevel.READER)


async def test_an_entity_that_is_not_there_is_not_found(world: World) -> None:
    """By anyone."""
    with pytest.raises(EntityNotFoundError):
        await _load(world, EntityId("404"), world.user_ref_id, AccessLevel.READER)
