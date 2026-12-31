"""Tests for asking the owner of an entity for access to it."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.request.status import AccessRequestStatus
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    load_request,
    request_access,
    todo_link,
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
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_user_asks_for_access(world: World) -> None:
    """At a level, which is then requested."""
    bob = await another_user(world)
    todo = await a_todo(world)

    request_ref_id = await request_access(
        world, todo, level=AccessLevel.COMMENTER, as_user=bob
    )

    request = await load_request(world, request_ref_id)
    assert request.entity == todo
    assert request.user_ref_id == bob
    assert request.access_level == AccessLevel.COMMENTER
    assert request.status == AccessRequestStatus.REQUESTED


async def test_asking_again_reopens_the_request(world: World) -> None:
    """Even a rejected one."""
    bob = await another_user(world)
    todo = await a_todo(world)
    first = await request_access(world, todo, as_user=bob)
    await world.execute(
        RejectAccessToEntityUseCase,
        RejectAccessToEntityArgs(access_request_ref_id=first),
    )

    again = await request_access(world, todo, level=AccessLevel.WRITER, as_user=bob)

    request = await load_request(world, again)
    assert again == first
    assert request.status == AccessRequestStatus.REQUESTED
    assert request.access_level == AccessLevel.WRITER


async def test_the_owner_does_not_ask(world: World) -> None:
    """They have all the access there is."""
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="already own"):
        await request_access(world, todo)


async def test_no_one_asks_to_own_it(world: World) -> None:
    """Only to read, comment or write."""
    bob = await another_user(world)
    todo = await a_todo(world)

    with pytest.raises(InputValidationError, match="reader, commenter, or writer"):
        await request_access(world, todo, level=AccessLevel.OWNER, as_user=bob)


async def test_only_what_can_be_shared_is_asked_for(world: World) -> None:
    """Not an email task, say."""
    bob = await another_user(world)

    with pytest.raises(InputValidationError, match="does not support shared access"):
        await request_access(
            world,
            EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")),
            as_user=bob,
        )


async def test_what_is_not_there_is_not_asked_for(world: World) -> None:
    """It is not found."""
    bob = await another_user(world)

    with pytest.raises(EntityNotFoundError):
        await request_access(world, todo_link(EntityId("404")), as_user=bob)
