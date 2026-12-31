"""Tests for granting a user access to an entity and to what it holds."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.service.grant_rights_to_user import (
    GrantRightsToUserService,
)
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    status_of,
    the_grant_of,
)
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def _grant(
    world: World, entity: EntityLink, user: EntityId, level: AccessLevel
) -> None:
    async with world.uow() as uow:
        await GrantRightsToUserService(concept_registry()).do_it(
            world.domain_context(),
            uow,
            entity,
            user,
            level,
        )


async def test_a_user_is_granted_a_level_on_an_entity(world: World) -> None:
    """With a grant, and the access status that comes of it."""
    bob = await another_user(world)
    todo = await a_todo(world)

    await _grant(world, todo, bob, AccessLevel.WRITER)

    grant = await the_grant_of(world, todo, bob)
    status = await status_of(world, todo, bob)
    assert grant.access_level == AccessLevel.WRITER
    assert status is not None
    assert (status.access_level, status.reason, status.access_grant_ref_id) == (
        AccessLevel.WRITER,
        AccessStatusReason.GRANT,
        grant.ref_id,
    )


async def test_granting_again_changes_the_level(world: World) -> None:
    """Of the same grant."""
    bob = await another_user(world)
    todo = await a_todo(world)
    await _grant(world, todo, bob, AccessLevel.READER)
    first = await the_grant_of(world, todo, bob)

    await _grant(world, todo, bob, AccessLevel.WRITER)

    again = await the_grant_of(world, todo, bob)
    status = await status_of(world, todo, bob)
    assert again.ref_id == first.ref_id
    assert again.access_level == AccessLevel.WRITER
    assert status is not None
    assert status.access_level == AccessLevel.WRITER


async def test_what_an_entity_holds_inherits_the_access(world: World) -> None:
    """The events of a stream, say."""
    bob = await another_user(world)
    stream_ref_id = await a_schedule_stream(world)
    event = (await an_event_in_day(world, stream_ref_id)).new_schedule_event_in_day
    stream = EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream_ref_id)
    event_link = EntityLink.std(
        NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value, event.ref_id
    )

    await _grant(world, stream, bob, AccessLevel.READER)

    grant = await the_grant_of(world, stream, bob)
    status = await status_of(world, event_link, bob)
    assert status is not None
    assert (status.access_level, status.reason, status.access_grant_ref_id) == (
        AccessLevel.READER,
        AccessStatusReason.INHERITED,
        grant.ref_id,
    )


async def test_only_a_crown_entity_is_granted_access_to(world: World) -> None:
    """Not a workspace, say."""
    bob = await another_user(world)
    workspace = EntityLink.std("Workspace", world.workspace_ref_id)

    with pytest.raises(ValueError, match="not a crown entity"):
        await _grant(world, workspace, bob, AccessLevel.READER)


async def test_what_is_held_but_not_shared_gets_no_status(world: World) -> None:
    """A todo's inbox task, which is seen through the todo."""
    bob = await another_user(world)
    todo = await a_todo(world)
    async with world.uow() as uow:
        (inbox_task,) = await uow.get_for(InboxTask).find_all_generic(
            parent_ref_id=None, allow_archived=False, owner=[todo]
        )

    await _grant(world, todo, bob, AccessLevel.READER)

    assert await status_of(world, todo, bob) is not None
    assert (
        await status_of(
            world,
            EntityLink.std(InboxTask.__name__, inbox_task.ref_id),
            bob,
        )
        is None
    )
