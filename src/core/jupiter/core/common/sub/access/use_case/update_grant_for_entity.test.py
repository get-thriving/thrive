"""Tests for the owner changing the level a shared entity is shared at."""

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
from jupiter.core.common.sub.access.use_case.update_grant_for_entity import (
    UpdateGrantForEntityArgs,
    UpdateGrantForEntityUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _update(
    world: World,
    entity: EntityLink,
    grant_ref_id: EntityId,
    level: AccessLevel,
    *,
    as_user: EntityId | None = None,
) -> None:
    result = await world.execute(
        UpdateGrantForEntityUseCase,
        UpdateGrantForEntityArgs(
            entity_type=NamedEntityTag(entity.the_type),
            entity_ref_id=entity.ref_id,
            access_grant_ref_id=grant_ref_id,
            access_level=level,
        ),
        as_user=as_user,
    )
    assert (result.access_grant_ref_id, result.access_level) == (grant_ref_id, level)


async def test_the_owner_changes_the_level(world: World) -> None:
    """Of the grant and of the access."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    await _update(world, todo, grant.ref_id, AccessLevel.WRITER)

    status = await status_of(world, todo, bob)
    assert (await the_grant_of(world, todo, bob)).access_level == AccessLevel.WRITER
    assert status is not None
    assert status.access_level == AccessLevel.WRITER


async def test_only_the_owner_changes_it(world: World) -> None:
    """Not the user granted."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, todo, grant.ref_id, AccessLevel.WRITER, as_user=bob)


async def test_the_grant_must_be_on_the_entity(world: World) -> None:
    """Not on another one."""
    bob = await another_user(world)
    todo = await a_todo(world)
    other = await a_todo(world, "Other")
    await invite(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)

    with pytest.raises(InputValidationError, match="does not belong"):
        await _update(world, other, grant.ref_id, AccessLevel.WRITER)


async def test_only_what_can_be_shared_has_grants_changed(world: World) -> None:
    """Not an email task, say."""
    with pytest.raises(InputValidationError, match="does not support shared access"):
        await _update(
            world,
            EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1")),
            EntityId("1"),
            AccessLevel.WRITER,
        )
