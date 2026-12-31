"""Tests for removing the access of a user, or to what a user owns."""

from jupiter.core.common.sub.access.sub.grant.root import AccessGrantRepository
from jupiter.core.common.sub.access.sub.grant.service.remove_access_for_workspace_and_user import (
    RemoveAccessForWorkspaceAndUserService,
)
from jupiter.core.common.sub.access.sub.request.root import AccessRequestRepository
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    grant_of,
    invite,
    invites_for,
    request_access,
    status_of,
    the_grant_of,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def _a_web_of_shares(
    world: World,
) -> tuple[EntityId, EntityId, EntityLink]:
    """Ann shares a todo with Bob and Bob asks to see another; Bob shares with Ann."""
    bob = await another_user(world)
    anns = await a_todo(world, "Ann's")
    anns_other = await a_todo(world, "Ann's other")
    bobs = await a_todo(world, "Bob's", as_user=bob)
    await invite(world, anns, bob)
    await request_access(world, anns_other, as_user=bob)
    await invite(world, bobs, world.user_ref_id, as_user=bob)
    return bob, (await the_grant_of(world, anns, bob)).ref_id, bobs


async def test_removing_a_user_removes_everything_they_were_granted(
    world: World,
) -> None:
    """Their grants, statuses, invites and requests, owned or shared."""
    bob, shared_grant, _ = await _a_web_of_shares(world)

    async with world.uow() as uow:
        await RemoveAccessForWorkspaceAndUserService().remove_for_user(
            world.domain_context(), uow, bob
        )

    async with world.uow() as uow:
        grants = await uow.get(AccessGrantRepository).find_all_for_user(
            bob, allow_archived=True
        )
        requests = await uow.get(AccessRequestRepository).find_all_for_user(
            bob, allow_archived=True
        )
        statuses = await uow.get(AccessStatusRepository).find_all_for_grant(
            shared_grant
        )
    assert grants == []
    assert requests == []
    assert statuses == []
    assert await invites_for(world, shared_grant, allow_archived=True) == []


async def test_removing_a_workspace_removes_the_access_to_what_its_user_owns(
    world: World,
) -> None:
    """Their own, and that of others, but not what others shared with them."""
    bob, shared_grant, bobs = await _a_web_of_shares(world)

    async with world.uow() as uow:
        await RemoveAccessForWorkspaceAndUserService().remove_for_workspace(
            world.domain_context(), uow, world.user_ref_id
        )

    async with world.uow() as uow:
        anns_grants = await uow.get(AccessGrantRepository).find_all_for_user(
            world.user_ref_id, allow_archived=True
        )
        requests = await uow.get(AccessRequestRepository).find_all_for_user(
            bob, allow_archived=True
        )
    assert [grant.entity for grant in anns_grants] == [bobs]
    assert requests == []
    assert await invites_for(world, shared_grant, allow_archived=True) == []
    assert await status_of(world, bobs, world.user_ref_id) is not None
    assert await grant_of(world, bobs, bob) is not None
