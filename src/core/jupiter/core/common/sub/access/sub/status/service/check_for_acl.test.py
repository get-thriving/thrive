"""Tests for checking that a user has access to entities, without loading them."""

import pytest
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.sub.status.service.check_for_acl import (
    CheckForAclService,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _check(
    world: World, ref_ids: list[EntityId], user: EntityId, level: AccessLevel
) -> None:
    async with world.uow() as uow:
        await CheckForAclService().do_it_for_many(uow, TodoTask, ref_ids, user, level)


async def test_a_user_with_enough_access_passes(world: World) -> None:
    """The owner for anything, the others up to their level."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob, level=AccessLevel.WRITER)

    async with world.uow() as uow:
        await CheckForAclService().do_it(
            uow, TodoTask, todo.ref_id, world.user_ref_id, AccessLevel.OWNER
        )
    await _check(world, [todo.ref_id], bob, AccessLevel.WRITER)


async def test_a_user_with_too_little_access_is_refused(world: World) -> None:
    """Or none at all."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    todo = await a_todo(world)
    await invite(world, todo, bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError, match="writer access"):
        await _check(world, [todo.ref_id], bob, AccessLevel.WRITER)
    with pytest.raises(UserNotAllowedAccessToEntityError, match="reader access"):
        await _check(world, [todo.ref_id], cat, AccessLevel.READER)


async def test_one_refused_entity_refuses_them_all(world: World) -> None:
    """Even when the others are allowed."""
    bob = await another_user(world)
    shared = await a_todo(world, "Shared")
    not_shared = await a_todo(world, "Not shared")
    await invite(world, shared, bob)

    with pytest.raises(UserNotAllowedAccessToEntityError, match=str(not_shared.ref_id)):
        await _check(world, [shared.ref_id, not_shared.ref_id], bob, AccessLevel.READER)


async def test_an_entity_that_is_not_there_is_not_found(world: World) -> None:
    """Rather than refused."""
    with pytest.raises(EntityNotFoundError, match="TodoTask 404 does not exist"):
        await _check(world, [EntityId("404")], world.user_ref_id, AccessLevel.READER)


async def test_no_entities_pass(world: World) -> None:
    """There is nothing to check."""
    await _check(world, [], world.user_ref_id, AccessLevel.OWNER)
