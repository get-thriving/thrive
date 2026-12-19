"""Tests for loading an access request, by who asked or by the owner."""

import pytest
from jupiter.core.common.sub.access.sub.request.use_case.load import (
    AccessRequestLoadArgs,
    AccessRequestLoadResult,
    AccessRequestLoadUseCase,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    request_access,
)
from jupiter.core.common.sub.access.use_case.cancel_access_to_entity import (
    CancelAccessToEntityArgs,
    CancelAccessToEntityUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World,
    ref_id: EntityId,
    as_user: EntityId,
    allow_archived: bool | None = None,
) -> AccessRequestLoadResult:
    return await world.execute(
        AccessRequestLoadUseCase,
        AccessRequestLoadArgs(ref_id=ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_the_owner_loads_it_to_accept_or_reject(world: World) -> None:
    """With the entity, who asked and who owns it."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)

    result = await _load(world, request_ref_id, world.user_ref_id)

    assert result.access_request.ref_id == request_ref_id
    assert result.entity.ref_id == todo.ref_id
    assert result.requester.ref_id == bob
    assert result.owner.ref_id == world.user_ref_id
    assert (result.can_accept, result.can_reject, result.can_cancel) == (
        True,
        True,
        False,
    )


async def test_who_asked_loads_it_to_cancel(world: World) -> None:
    """Nothing else."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)

    result = await _load(world, request_ref_id, bob)

    assert (result.can_accept, result.can_reject, result.can_cancel) == (
        False,
        False,
        True,
    )


async def test_a_cancelled_request_does_nothing(world: World) -> None:
    """It is loaded archived."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)
    await world.execute(
        CancelAccessToEntityUseCase,
        CancelAccessToEntityArgs(access_request_ref_id=request_ref_id),
        as_user=bob,
    )

    result = await _load(world, request_ref_id, world.user_ref_id, True)

    assert (result.can_accept, result.can_reject, result.can_cancel) == (
        False,
        False,
        False,
    )


async def test_no_one_else_loads_it(world: World) -> None:
    """Who neither asked nor owns it."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, request_ref_id, cat)
