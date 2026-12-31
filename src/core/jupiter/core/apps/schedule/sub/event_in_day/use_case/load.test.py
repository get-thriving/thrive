"""Tests for loading an event in a day."""

import pytest
from jupiter.core.apps.schedule.sub.event_in_day.root import ScheduleEventInDay
from jupiter.core.apps.schedule.sub.event_in_day.service.load import (
    ScheduleEventInDayLoadResult,
)
from jupiter.core.apps.schedule.sub.event_in_day.use_case.archive import (
    ScheduleEventInDayArchiveArgs,
    ScheduleEventInDayArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.event_in_day.use_case.load import (
    ScheduleEventInDayLoadArgs,
    ScheduleEventInDayLoadUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_event_in_day,
    event_in_day_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    event: ScheduleEventInDay,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> ScheduleEventInDayLoadResult:
    return await world.execute(
        ScheduleEventInDayLoadUseCase,
        ScheduleEventInDayLoadArgs(ref_id=event.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_the_owner_loads_an_event_with_what_hangs_off_it(world: World) -> None:
    """Its block, stream, note, tags, contacts, location and publishing."""
    stream = await a_stream(world, "Home")
    event = (await an_event_in_day(world, stream)).new_schedule_event_in_day
    await dress_up(world, event_in_day_link(event), publish=True)

    result = await _load(world, event)

    assert result.schedule_event_in_day.ref_id == event.ref_id
    assert result.time_event_in_day_block.owner == event_in_day_link(event)
    assert result.schedule_stream.ref_id == stream.ref_id
    assert str(result.schedule_stream.name) == "Home"
    assert result.note is not None
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert result.publish_entity is not None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_an_archived_event_is_loaded_only_when_asked(world: World) -> None:
    """With its archived block."""
    stream = await a_stream(world)
    event = (await an_event_in_day(world, stream)).new_schedule_event_in_day
    await world.execute(
        ScheduleEventInDayArchiveUseCase,
        ScheduleEventInDayArchiveArgs(ref_id=event.ref_id),
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, event)
    result = await _load(world, event, allow_archived=True)
    assert result.schedule_event_in_day.archived
    assert result.time_event_in_day_block.archived


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """Reading needs a grant, of the event alone if need be."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    stream = await a_stream(world)
    event = (await an_event_in_day(world, stream)).new_schedule_event_in_day
    await invite(world, event_in_day_link(event), bob, level=AccessLevel.READER)

    result = await _load(world, event, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, event, as_user=grace)

    assert result.schedule_stream.ref_id == stream.ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
