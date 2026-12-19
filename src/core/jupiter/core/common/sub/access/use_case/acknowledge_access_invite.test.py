"""Tests for a user acknowledging they were invited to an entity."""

import pytest
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    invites_for,
    status_of,
    the_grant_of,
    the_invite_for,
)
from jupiter.core.common.sub.access.use_case.acknowledge_access_invite import (
    AcknowledgeAccessInviteArgs,
    AcknowledgeAccessInviteUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _acknowledge(
    world: World, invite_ref_id: EntityId, as_user: EntityId
) -> None:
    result = await world.execute(
        AcknowledgeAccessInviteUseCase,
        AcknowledgeAccessInviteArgs(access_invite_ref_id=invite_ref_id),
        as_user=as_user,
    )
    assert result.access_invite_ref_id == invite_ref_id


async def test_the_invited_user_acknowledges_it(world: World) -> None:
    """The invite is archived and the access stays, however often it is done."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    access_invite = await the_invite_for(world, todo, bob)

    await _acknowledge(world, access_invite.ref_id, bob)
    await _acknowledge(world, access_invite.ref_id, bob)

    grant = await the_grant_of(world, todo, bob)
    assert await invites_for(world, grant.ref_id) == []
    assert await status_of(world, todo, bob) is not None


async def test_no_one_else_acknowledges_it(world: World) -> None:
    """Not even the owner."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    access_invite = await the_invite_for(world, todo, bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _acknowledge(world, access_invite.ref_id, world.user_ref_id)
