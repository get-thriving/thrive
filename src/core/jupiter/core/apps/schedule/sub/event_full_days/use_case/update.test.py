"""Tests for changing an event of whole days."""

from typing import Any

import pytest
from jupiter.core.apps.schedule.sub.event_full_days.name import (
    ScheduleEventFullDaysName,
)
from jupiter.core.apps.schedule.sub.event_full_days.root import ScheduleEventFullDays
from jupiter.core.apps.schedule.sub.event_full_days.use_case.update import (
    ScheduleEventFullDaysUpdateArgs,
    ScheduleEventFullDaysUpdateResult,
    ScheduleEventFullDaysUpdateUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    a_synced_stream,
    an_event_full_days,
    an_ical_full_days_event,
    event_full_days_link,
    events_full_days_of,
    full_days_block_of,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    event: ScheduleEventFullDays,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> ScheduleEventFullDaysUpdateResult:
    fields: dict[str, UpdateAction[Any]] = {
        name: (
            UpdateAction.change_to(changes[name])
            if name in changes
            else UpdateAction.do_nothing()
        )
        for name in ("name", "start_date", "duration_days")
    }
    return await world.execute(
        ScheduleEventFullDaysUpdateUseCase,
        ScheduleEventFullDaysUpdateArgs(ref_id=event.ref_id, **fields),
        as_user=as_user,
    )


async def test_an_event_is_renamed_and_moved(world: World) -> None:
    """The event and its block both change."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days

    result = await _update(
        world,
        event,
        name=ScheduleEventFullDaysName("Holiday"),
        start_date=ADate.from_str("2026-07-01"),
        duration_days=5,
    )

    (stored,) = await events_full_days_of(world, stream)
    block = await full_days_block_of(world, stored)
    assert str(stored.name) == "Holiday"
    assert result.updated_time_event_full_days_block == block
    assert (str(block.start_date), block.duration_days) == ("2026-07-01", 5)


async def test_a_bad_duration_changes_nothing(world: World) -> None:
    """Not even the name, asked for together."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days

    with pytest.raises(InputValidationError, match="Duration"):
        await _update(
            world, event, name=ScheduleEventFullDaysName("Holiday"), duration_days=0
        )

    (stored,) = await events_full_days_of(world, stream)
    assert str(stored.name) == "Conference"


async def test_an_event_of_a_followed_calendar_is_not_changed_by_hand(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The calendar decides."""
    stream = await a_synced_stream(
        world, monkeypatch, an_ical_full_days_event("a@x", "X")
    )
    (event,) = await events_full_days_of(world, stream)

    with pytest.raises(InputValidationError, match="non-user"):
        await _update(world, event, name=ScheduleEventFullDaysName("Mine"))


async def test_a_writer_changes_one_but_a_reader_cannot(world: World) -> None:
    """Changing needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    await invite(world, event_full_days_link(event), bob, level=AccessLevel.READER)
    await invite(world, event_full_days_link(event), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, event, as_user=bob, duration_days=3)
    result = await _update(world, event, as_user=grace, duration_days=3)

    assert result.updated_time_event_full_days_block.duration_days == 3
