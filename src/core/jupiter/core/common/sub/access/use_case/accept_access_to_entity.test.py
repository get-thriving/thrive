"""Tests for the owner granting the access a user asked for."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.request.status import AccessRequestStatus
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    load_request,
    request_access,
    status_of,
    store_request,
    the_grant_of,
)
from jupiter.core.common.sub.access.use_case.accept_access_to_entity import (
    AcceptAccessToEntityArgs,
    AcceptAccessToEntityUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _accept(
    world: World, request_ref_id: EntityId, *, as_user: EntityId | None = None
) -> EntityId:
    result = await world.execute(
        AcceptAccessToEntityUseCase,
        AcceptAccessToEntityArgs(access_request_ref_id=request_ref_id),
        as_user=as_user,
    )
    return result.access_request_ref_id


async def test_the_owner_accepts_and_the_user_gets_the_access(world: World) -> None:
    """At the level they asked for."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(
        world, todo, level=AccessLevel.WRITER, as_user=bob
    )

    assert await _accept(world, request_ref_id) == request_ref_id

    request = await load_request(world, request_ref_id)
    status = await status_of(world, todo, bob)
    assert request.status == AccessRequestStatus.ACCEPTED
    assert (await the_grant_of(world, todo, bob)).access_level == AccessLevel.WRITER
    assert status is not None
    assert status.access_level == AccessLevel.WRITER


async def test_a_request_is_accepted_once(world: World) -> None:
    """After that it is decided."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)
    await _accept(world, request_ref_id)

    with pytest.raises(InputValidationError, match="Cannot accept"):
        await _accept(world, request_ref_id)


async def test_only_the_owner_accepts(world: World) -> None:
    """Not who asked."""
    bob = await another_user(world)
    todo = await a_todo(world)
    request_ref_id = await request_access(world, todo, as_user=bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _accept(world, request_ref_id, as_user=bob)


async def test_a_request_for_what_cannot_be_shared_is_refused(world: World) -> None:
    """Not an email task, say."""
    bob = await another_user(world)
    request = await store_request(
        world, EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")), bob
    )

    with pytest.raises(InputValidationError, match="does not support shared access"):
        await _accept(world, request.ref_id)
