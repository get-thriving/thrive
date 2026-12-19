"""Tests for a user taking back the access they asked for."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    load_request,
    request_access,
)
from jupiter.core.common.sub.access.use_case.cancel_access_to_entity import (
    CancelAccessToEntityArgs,
    CancelAccessToEntityUseCase,
)
from jupiter.core.common.sub.access.use_case.reject_access_to_entity import (
    RejectAccessToEntityArgs,
    RejectAccessToEntityUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _cancel(world: World, request_ref_id: EntityId, as_user: EntityId) -> None:
    await world.execute(
        CancelAccessToEntityUseCase,
        CancelAccessToEntityArgs(access_request_ref_id=request_ref_id),
        as_user=as_user,
    )


async def test_who_asked_cancels_the_request(world: World) -> None:
    """It is archived, and cannot be cancelled again."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)

    await _cancel(world, request_ref_id, bob)

    assert (await load_request(world, request_ref_id)).archived
    with pytest.raises(EntityNotFoundError):
        await _cancel(world, request_ref_id, bob)


async def test_no_one_else_cancels_it(world: World) -> None:
    """Not the owner, who rejects it instead."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _cancel(world, request_ref_id, world.user_ref_id)


async def test_a_decided_request_is_not_cancelled(world: World) -> None:
    """It is past that."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)
    await world.execute(
        RejectAccessToEntityUseCase,
        RejectAccessToEntityArgs(access_request_ref_id=request_ref_id),
    )

    with pytest.raises(InputValidationError, match="Cannot cancel"):
        await _cancel(world, request_ref_id, bob)
