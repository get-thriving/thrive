"""Tests for loading an invite, by the user invited."""

import pytest
from jupiter.core.common.sub.access.sub.invite.use_case.load import (
    AccessInviteLoadArgs,
    AccessInviteLoadResult,
    AccessInviteLoadUseCase,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    the_grant_of,
    the_invite_for,
)
from jupiter.core.common.sub.access.use_case.remove_grant_for_entity import (
    RemoveGrantForEntityArgs,
    RemoveGrantForEntityUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _load(
    world: World,
    ref_id: EntityId,
    as_user: EntityId,
    allow_archived: bool | None = None,
) -> AccessInviteLoadResult:
    return await world.execute(
        AccessInviteLoadUseCase,
        AccessInviteLoadArgs(ref_id=ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_the_invited_user_loads_it(world: World) -> None:
    """With the grant, the entity and who owns it, and may turn it down."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    access_invite = await the_invite_for(world, todo, bob)

    result = await _load(world, access_invite.ref_id, bob)

    assert result.access_invite.ref_id == access_invite.ref_id
    assert result.access_grant.user_ref_id == bob
    assert result.entity.ref_id == todo.ref_id
    assert result.owner.ref_id == world.user_ref_id
    assert result.can_cancel


async def test_an_invite_to_a_revoked_grant_cannot_be_turned_down(
    world: World,
) -> None:
    """It is loaded archived."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    access_invite = await the_invite_for(world, todo, bob)
    grant = await the_grant_of(world, todo, bob)
    await world.execute(
        RemoveGrantForEntityUseCase,
        RemoveGrantForEntityArgs(
            entity_type=NamedEntityTag.TODO_TASK,
            entity_ref_id=todo.ref_id,
            access_grant_ref_id=grant.ref_id,
        ),
    )

    result = await _load(world, access_invite.ref_id, bob, allow_archived=True)

    assert result.access_invite.archived
    assert not result.can_cancel


async def test_no_one_else_loads_it(world: World) -> None:
    """Not even the owner."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    access_invite = await the_invite_for(world, todo, bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, access_invite.ref_id, world.user_ref_id)
