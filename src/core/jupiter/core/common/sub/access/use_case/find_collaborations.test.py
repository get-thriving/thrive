"""Tests for listing what a user shares, and what is shared with them."""

from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
    request_access,
    the_invite_for,
)
from jupiter.core.common.sub.access.use_case.acknowledge_access_invite import (
    AcknowledgeAccessInviteArgs,
    AcknowledgeAccessInviteUseCase,
)
from jupiter.core.common.sub.access.use_case.find_collaborations import (
    FindCollaborationsArgs,
    FindCollaborationsResult,
    FindCollaborationsUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World, *, as_user: EntityId | None = None
) -> FindCollaborationsResult:
    return await world.execute(
        FindCollaborationsUseCase,
        FindCollaborationsArgs(allow_archived=None),
        as_user=as_user,
    )


async def test_each_side_sees_the_shares_invites_and_requests(world: World) -> None:
    """From where they stand, with the other user."""
    bob = await another_user(world)
    anns = await a_todo(world, "Ann's")
    anns_other = await a_todo(world, "Ann's other")
    bobs = await a_todo(world, "Bob's", as_user=bob)
    await invite(world, anns, bob)
    await invite(world, bobs, world.user_ref_id, as_user=bob)
    await request_access(world, anns_other, as_user=bob)

    for_ann = await _find(world)
    for_bob = await _find(world, as_user=bob)

    assert [entry.entity.ref_id for entry in for_ann.shared_by_me] == [anns.ref_id]
    assert [entry.subject.ref_id for entry in for_ann.shared_by_me] == [bob]
    assert [entry.entity.ref_id for entry in for_ann.shared_with_me] == [bobs.ref_id]
    assert [entry.subject.ref_id for entry in for_ann.shared_with_me] == [bob]
    assert [entry.entity.ref_id for entry in for_ann.invites] == [bobs.ref_id]
    assert [entry.entity.ref_id for entry in for_ann.incoming_requests] == [
        anns_other.ref_id
    ]
    assert [entry.subject.ref_id for entry in for_ann.incoming_requests] == [bob]
    assert for_ann.outgoing_requests == []
    assert [user.ref_id for user in for_ann.users] == [bob]

    assert [entry.entity.ref_id for entry in for_bob.shared_with_me] == [anns.ref_id]
    assert [entry.entity.ref_id for entry in for_bob.invites] == [anns.ref_id]
    assert [entry.subject.ref_id for entry in for_bob.invites] == [world.user_ref_id]
    assert [entry.entity.ref_id for entry in for_bob.outgoing_requests] == [
        anns_other.ref_id
    ]
    assert [entry.subject.ref_id for entry in for_bob.outgoing_requests] == [
        world.user_ref_id
    ]
    assert for_bob.incoming_requests == []


async def test_an_acknowledged_invite_is_no_longer_listed(world: World) -> None:
    """The share stays."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await invite(world, todo, bob)
    access_invite = await the_invite_for(world, todo, bob)
    await world.execute(
        AcknowledgeAccessInviteUseCase,
        AcknowledgeAccessInviteArgs(access_invite_ref_id=access_invite.ref_id),
        as_user=bob,
    )

    result = await _find(world, as_user=bob)

    assert result.invites == []
    assert [entry.entity.ref_id for entry in result.shared_with_me] == [todo.ref_id]


async def test_newest_shares_come_first(world: World) -> None:
    """By when they last changed."""
    bob = await another_user(world)
    first = await a_todo(world, "First")
    second = await a_todo(world, "Second")
    await invite(world, first, bob)
    world.time.advance(minutes=5)
    await invite(world, second, bob)

    result = await _find(world)

    assert [entry.entity.ref_id for entry in result.shared_by_me] == [
        second.ref_id,
        first.ref_id,
    ]


async def test_a_user_with_no_shares_sees_none(world: World) -> None:
    """Their own entities are not listed."""
    await a_todo(world)

    result = await _find(world)

    assert result == FindCollaborationsResult(
        invites=[],
        shared_with_me=[],
        shared_by_me=[],
        incoming_requests=[],
        outgoing_requests=[],
        users=[],
    )


async def test_what_was_archived_is_not_listed(world: World) -> None:
    """Not unless archived things are asked for."""
    bob = await another_user(world)
    anns = await a_todo(world, "Ann's")
    anns_other = await a_todo(world, "Ann's other")
    await invite(world, anns, bob)
    await request_access(world, anns_other, as_user=bob)
    async with world.uow() as uow:
        for link in (anns, anns_other):
            todo = await uow.get_for(TodoTask).load_by_id(link.ref_id)
            await uow.get_for(TodoTask).save(
                todo.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
            )

    for_ann = await _find(world)
    for_bob = await _find(world, as_user=bob)

    assert for_ann.shared_by_me == []
    assert for_ann.incoming_requests == []
    assert for_bob.shared_with_me == []
    assert for_bob.invites == []
    assert for_bob.outgoing_requests == []
