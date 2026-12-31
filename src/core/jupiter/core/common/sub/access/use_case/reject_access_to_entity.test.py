"""Tests for the owner refusing the access a user asked for."""

import pytest
from jupiter.core.common.sub.access.sub.request.status import AccessRequestStatus
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    grant_of,
    load_request,
    request_access,
    status_of,
    store_request,
)
from jupiter.core.common.sub.access.use_case.reject_access_to_entity import (
    RejectAccessToEntityArgs,
    RejectAccessToEntityUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _reject(
    world: World, request_ref_id: EntityId, *, as_user: EntityId | None = None
) -> EntityId:
    result = await world.execute(
        RejectAccessToEntityUseCase,
        RejectAccessToEntityArgs(access_request_ref_id=request_ref_id),
        as_user=as_user,
    )
    return result.access_request_ref_id


async def test_the_owner_rejects_and_the_user_gets_nothing(world: World) -> None:
    """The request is rejected."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)

    assert await _reject(world, request_ref_id) == request_ref_id

    assert (await load_request(world, request_ref_id)).status == (
        AccessRequestStatus.REJECTED
    )
    assert await grant_of(world, todo, bob) is None
    assert await status_of(world, todo, bob) is None


async def test_a_request_is_rejected_once(world: World) -> None:
    """After that it is decided."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)
    await _reject(world, request_ref_id)

    with pytest.raises(InputValidationError, match="Cannot reject"):
        await _reject(world, request_ref_id)


async def test_only_the_owner_rejects(world: World) -> None:
    """Not who asked."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _reject(world, request_ref_id, as_user=bob)


async def test_a_request_for_what_cannot_be_shared_is_refused(world: World) -> None:
    """Not an email task, say."""
    bob = await another_user(world)
    request = await store_request(
        world, EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")), bob
    )

    with pytest.raises(InputValidationError, match="does not support shared access"):
        await _reject(world, request.ref_id)
