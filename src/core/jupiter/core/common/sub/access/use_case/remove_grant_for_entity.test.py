"""Tests for revoking, or giving up, a grant on a shared entity."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    status_of,
    the_grant_of,
)
from jupiter.core.common.sub.access.use_case.remove_grant_for_entity import (
    RemoveGrantForEntityArgs,
    RemoveGrantForEntityUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _remove(
    world: World,
    entity: EntityLink,
    grant_ref_id: EntityId,
    *,
    as_user: EntityId | None = None,
) -> None:
    result = await world.execute(
        RemoveGrantForEntityUseCase,
        RemoveGrantForEntityArgs(
            entity_type=NamedEntityTag(entity.the_type),
            entity_ref_id=entity.ref_id,
            access_grant_ref_id=grant_ref_id,
        ),
        as_user=as_user,
    )
    assert result.access_grant_ref_id == grant_ref_id


@pytest.mark.parametrize("by_the_owner", [True, False])
async def test_the_owner_or_the_user_granted_removes_a_grant(
    world: World, by_the_owner: bool
) -> None:
    """The access goes with it."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    await _remove(world, todo, grant.ref_id, as_user=None if by_the_owner else bob)

    assert (await the_grant_of(world, todo, bob, allow_archived=True)).archived
    assert await status_of(world, todo, bob) is None


async def test_no_one_else_removes_it(world: World) -> None:
    """Not a writer it is shared with."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    todo = await a_todo(world)
    await invite(world, todo, bob, cat, level=AccessLevel.WRITER)
    grant = await the_grant_of(world, todo, bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, todo, grant.ref_id, as_user=cat)


async def test_the_grant_must_be_on_the_entity(world: World) -> None:
    """Not on another one."""
    bob = await another_user(world)
    todo = await a_todo(world)
    other = await a_todo(world, "Other")
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    with pytest.raises(InputValidationError, match="does not belong"):
        await _remove(world, other, grant.ref_id)


async def test_only_what_can_be_shared_has_grants_removed(world: World) -> None:
    """Not an email task, say."""
    with pytest.raises(InputValidationError, match="does not support shared access"):
        await _remove(
            world,
            EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")),
            EntityId("1"),
        )
