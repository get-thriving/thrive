"""Tests for seeing who has access to an entity, and why."""

import pytest
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
)
from jupiter.core.common.sub.access.use_case.get_access_for_entity import (
    GetAccessForEntityArgs,
    GetAccessForEntityResult,
    GetAccessForEntityUseCase,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _get(
    world: World, entity: EntityLink, *, as_user: EntityId | None = None
) -> GetAccessForEntityResult:
    return await world.execute(
        GetAccessForEntityUseCase,
        GetAccessForEntityArgs(
            entity_type=NamedEntityTag(entity.the_type), entity_ref_id=entity.ref_id
        ),
        as_user=as_user,
    )


async def test_the_owner_comes_first_then_who_it_is_shared_with(
    world: World,
) -> None:
    """Each with their grant and their user."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    todo = await a_todo(world)
    await invite(world, todo, cat, level=AccessLevel.WRITER)
    await invite(world, todo, bob)

    result = await _get(world, todo, as_user=bob)

    assert [
        (entry.access_status.user_ref_id, entry.access_status.access_level)
        for entry in result.entries
    ] == [
        (world.user_ref_id, AccessLevel.OWNER),
        *sorted(
            [(bob, AccessLevel.READER), (cat, AccessLevel.WRITER)],
            key=lambda pair: pair[0].as_int(),
        ),
    ]
    assert all(entry.source_entity_name is None for entry in result.entries)
    assert {user.ref_id for user in result.users} == {world.user_ref_id, bob, cat}


async def test_inherited_access_names_where_it_comes_from(world: World) -> None:
    """The stream an event is in."""
    bob = await another_user(world)
    stream_ref_id = await a_schedule_stream(world)
    event = (await an_event_in_day(world, stream_ref_id)).new_schedule_event_in_day
    await invite(
        world, EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream_ref_id), bob
    )

    result = await _get(
        world,
        EntityLink.std(NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value, event.ref_id),
    )

    (bobs,) = [
        entry for entry in result.entries if entry.access_status.user_ref_id == bob
    ]
    assert bobs.access_status.reason == AccessStatusReason.INHERITED
    assert bobs.source_entity_name == "Work"


async def test_someone_without_access_sees_nothing(world: World) -> None:
    """It is refused."""
    bob = await another_user(world)
    todo = await a_todo(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _get(world, todo, as_user=bob)


async def test_only_what_can_be_shared_has_access_to_see(world: World) -> None:
    """Not an email task, say."""
    with pytest.raises(InputValidationError, match="does not support shared access"):
        await _get(
            world, EntityLink.std(NamedEntityTag.EMAIL_TASK.value, EntityId("1"))
        )


async def test_access_from_one_place_names_it_for_each_user(world: World) -> None:
    """The stream is looked up once, for all who have access through it."""
    bob = await another_user(world)
    cat = await another_user(world, "Cat", "cat@example.com")
    stream_ref_id = await a_schedule_stream(world)
    event = (await an_event_in_day(world, stream_ref_id)).new_schedule_event_in_day
    stream = EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream_ref_id)
    await invite(world, stream, bob)
    await invite(world, stream, cat)

    result = await _get(
        world,
        EntityLink.std(NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value, event.ref_id),
    )

    assert {
        entry.access_status.user_ref_id: entry.source_entity_name
        for entry in result.entries
        if entry.access_status.user_ref_id in (bob, cat)
    } == {bob: "Work", cat: "Work"}
