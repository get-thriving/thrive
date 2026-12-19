"""Tests for a user turning down what they were invited to."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.sub.invite.root import AccessInvite
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    invites_for,
    status_of,
    store_grant,
    store_invite,
    the_grant_of,
    the_invite_for,
)
from jupiter.core.common.sub.access.use_case.cancel_access_invite import (
    CancelAccessInviteArgs,
    CancelAccessInviteUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _cancel(world: World, invite_ref_id: EntityId, as_user: EntityId) -> None:
    result = await world.execute(
        CancelAccessInviteUseCase,
        CancelAccessInviteArgs(access_invite_ref_id=invite_ref_id),
        as_user=as_user,
    )
    assert result.access_invite_ref_id == invite_ref_id


async def test_the_invited_user_turns_it_down(world: World) -> None:
    """The grant and the invite are archived, and the access is gone."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    access_invite = await the_invite_for(world, todo, bob)

    await _cancel(world, access_invite.ref_id, bob)

    grant = await the_grant_of(world, todo, bob, allow_archived=True)
    assert grant.archived
    assert await invites_for(world, grant.ref_id) == []
    assert await status_of(world, todo, bob) is None


async def test_an_invite_to_a_revoked_grant_is_archived(world: World) -> None:
    """Once, and after that nothing happens."""
    bob = await another_user(world)
    todo = await a_todo(world)
    grant = await store_grant(
        world, todo, bob, archival_reason=JupiterArchivalReason.USER
    )
    access_invite = await store_invite(world, grant.ref_id)

    await _cancel(world, access_invite.ref_id, bob)
    await _cancel(world, access_invite.ref_id, bob)

    async with world.uow() as uow:
        stored = await uow.get_for(AccessInvite).load_by_id(
            access_invite.ref_id, allow_archived=True
        )
    assert stored.archived


async def test_no_one_else_turns_it_down(world: World) -> None:
    """Not even the owner, who revokes the grant instead."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    access_invite = await the_invite_for(world, todo, bob)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _cancel(world, access_invite.ref_id, world.user_ref_id)
