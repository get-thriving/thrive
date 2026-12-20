"""Tests for changing an event in a day."""

from typing import Any

import pytest
from jupiter.core.apps.schedule.sub.event_in_day.name import ScheduleEventInDayName
from jupiter.core.apps.schedule.sub.event_in_day.root import ScheduleEventInDay
from jupiter.core.apps.schedule.sub.event_in_day.use_case.update import (
    ScheduleEventInDayUpdateArgs,
    ScheduleEventInDayUpdateResult,
    ScheduleEventInDayUpdateUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    a_synced_stream,
    an_event_in_day,
    an_ical_in_day_event,
    event_in_day_link,
    events_in_day_of,
    in_day_block_of,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_FIELDS = (
    "name",
    "start_date",
    "start_time_in_day",
    "duration_mins",
    "buffer_before_mins",
    "buffer_after_mins",
)


async def _update(
    world: World,
    event: ScheduleEventInDay,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> ScheduleEventInDayUpdateResult:
    fields: dict[str, UpdateAction[Any]] = {
        name: (
            UpdateAction.change_to(changes[name])
            if name in changes
            else UpdateAction.do_nothing()
        )
        for name in _FIELDS
    }
    return await world.execute(
        ScheduleEventInDayUpdateUseCase,
        ScheduleEventInDayUpdateArgs(ref_id=event.ref_id, **fields),
        as_user=as_user,
    )


async def test_an_event_is_renamed_and_moved_in_time(world: World) -> None:
    """The event and its block both change."""
    stream = await a_stream(world)
    event = (await an_event_in_day(world, stream)).new_schedule_event_in_day

    result = await _update(
        world,
        event,
        name=ScheduleEventInDayName("Retro"),
        start_date=ADate.from_str("2026-06-16"),
        start_time_in_day=TimeInDay.from_parts(14, 30),
        duration_mins=90,
        buffer_before_mins=10,
    )

    (stored,) = await events_in_day_of(world, stream)
    block = await in_day_block_of(world, stored)
    assert str(stored.name) == "Retro"
    assert result.updated_time_event_in_day_block == block
    assert str(block.start_date) == "2026-06-16"
    assert block.start_time_in_day == TimeInDay.from_parts(14, 30)
    assert (block.duration_mins, block.buffer_before_mins) == (90, 10)


async def test_a_bad_duration_changes_nothing(world: World) -> None:
    """Not even the name, asked for together."""
    stream = await a_stream(world)
    event = (await an_event_in_day(world, stream)).new_schedule_event_in_day

    with pytest.raises(InputValidationError, match="Duration"):
        await _update(
            world, event, name=ScheduleEventInDayName("Retro"), duration_mins=0
        )

    (stored,) = await events_in_day_of(world, stream)
    assert str(stored.name) == "Stand-up"


async def test_an_event_of_a_followed_calendar_is_not_changed_by_hand(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The calendar decides."""
    stream = await a_synced_stream(world, monkeypatch, an_ical_in_day_event("a@x", "X"))
    (event,) = await events_in_day_of(world, stream)

    with pytest.raises(InputValidationError, match="non-user"):
        await _update(world, event, name=ScheduleEventInDayName("Mine"))


async def test_a_writer_changes_one_but_a_reader_cannot(world: World) -> None:
    """Changing needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    stream = await a_stream(world)
    event = (await an_event_in_day(world, stream)).new_schedule_event_in_day
    await invite(world, event_in_day_link(event), bob, level=AccessLevel.READER)
    await invite(world, event_in_day_link(event), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, event, as_user=bob, duration_mins=30)
    result = await _update(world, event, as_user=grace, duration_mins=30)

    assert result.updated_time_event_in_day_block.duration_mins == 30
