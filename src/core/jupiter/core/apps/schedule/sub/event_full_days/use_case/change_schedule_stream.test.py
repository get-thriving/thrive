"""Tests for moving an event to another schedule stream."""

import pytest
from jupiter.core.apps.schedule.sub.event_full_days.root import ScheduleEventFullDays
from jupiter.core.apps.schedule.sub.event_full_days.use_case.change_schedule_stream import (
    ScheduleEventFullDaysChangeScheduleStreamArgs,
    ScheduleEventFullDaysChangeScheduleStreamUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_synced_stream,
    an_external_stream,
    an_ical_full_days_event,
    events_full_days_of,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.reason import AccessStatusReason
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    link_to,
    status_of,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_full_days,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError


async def _move(
    world: World, ref_id: EntityId, stream_ref_id: EntityId, as_user: EntityId
) -> ScheduleEventFullDays:
    await world.execute(
        ScheduleEventFullDaysChangeScheduleStreamUseCase,
        ScheduleEventFullDaysChangeScheduleStreamArgs(
            ref_id=ref_id, schedule_stream_ref_id=stream_ref_id
        ),
        as_user=as_user,
    )
    async with world.uow() as uow:
        return await uow.get_for(ScheduleEventFullDays).load_by_id(ref_id)


async def test_an_event_moves_to_another_stream(world: World) -> None:
    """Of the same user, who still owns it."""
    first = await a_schedule_stream(world)
    second = await a_schedule_stream(world)
    event = (await an_event_full_days(world, first)).new_schedule_event_full_days

    moved = await _move(world, event.ref_id, second, world.user_ref_id)

    assert moved.schedule_stream_ref_id == second
    status = await status_of(world, link_to(moved), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_an_event_moved_to_a_shared_stream_is_its_owners(world: World) -> None:
    """Whoever moved it there keeps what the stream gives them."""
    bob = await another_user(world)
    anns_stream = await a_schedule_stream(world)
    await invite(
        world,
        EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, anns_stream),
        bob,
        level=AccessLevel.WRITER,
    )
    bobs_stream = await a_schedule_stream(world, as_user=bob)
    event = (
        await an_event_full_days(world, bobs_stream, as_user=bob)
    ).new_schedule_event_full_days

    moved = await _move(world, event.ref_id, anns_stream, bob)

    anns = await status_of(world, link_to(moved), world.user_ref_id)
    bobs = await status_of(world, link_to(moved), bob)
    assert anns is not None
    assert (anns.access_level, anns.reason) == (
        AccessLevel.OWNER,
        AccessStatusReason.GRANT,
    )
    assert bobs is not None
    assert (bobs.access_level, bobs.reason) == (
        AccessLevel.WRITER,
        AccessStatusReason.INHERITED,
    )


async def test_an_event_of_a_calendar_stays_in_it(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The calendar has it."""
    calendar = await a_synced_stream(
        world, monkeypatch, an_ical_full_days_event("e-1", "Standup")
    )
    [event] = await events_full_days_of(world, calendar)
    mine = await a_schedule_stream(world)

    with pytest.raises(InputValidationError, match="non-user schedule event"):
        await _move(world, event.ref_id, mine, world.user_ref_id)


async def test_an_event_cannot_go_into_a_calendar(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only the calendar puts events there."""
    calendar = await an_external_stream(world, monkeypatch)
    event = (
        await an_event_full_days(world, await a_schedule_stream(world))
    ).new_schedule_event_full_days

    with pytest.raises(InputValidationError, match="non-user schedule stream"):
        await _move(world, event.ref_id, calendar.ref_id, world.user_ref_id)


async def test_an_event_moved_to_its_own_stream_is_left_as_it_is(
    world: World,
) -> None:
    """Nothing is saved."""
    stream = await a_schedule_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days

    moved = await _move(world, event.ref_id, stream, world.user_ref_id)

    assert moved == event
