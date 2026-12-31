"""Tests for making an event of whole days by hand."""

import pytest
from jupiter.core.apps.schedule.sub.stream.use_case.archive import (
    ScheduleStreamArchiveArgs,
    ScheduleStreamArchiveUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    a_synced_stream,
    an_event_full_days,
    event_full_days_link,
    stream_link,
    the_schedule_domain,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    status_of,
)
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_an_event_is_made_in_its_stream_with_its_block(world: World) -> None:
    """In the user's schedule, and owned by them."""
    stream = await a_stream(world)

    result = await an_event_full_days(world, stream)

    event = result.new_schedule_event_full_days
    block = result.new_time_event_full_day_block
    assert event.schedule_stream_ref_id == stream.ref_id
    assert event.schedule_domain.ref_id == (await the_schedule_domain(world)).ref_id
    assert block.owner == event_full_days_link(event)
    assert str(block.start_date) == "2026-06-15"
    status = await status_of(world, event_full_days_link(event), world.user_ref_id)
    assert status is not None
    assert status.access_level == AccessLevel.OWNER


async def test_a_followed_calendar_takes_no_events_by_hand(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its events are the calendar's."""
    stream = await a_synced_stream(world, monkeypatch)

    with pytest.raises(InputValidationError, match="can't be modified"):
        await an_event_full_days(world, stream)


async def test_an_archived_stream_takes_no_events(world: World) -> None:
    """It is gone from view."""
    stream = await a_stream(world)
    await world.execute(
        ScheduleStreamArchiveUseCase, ScheduleStreamArchiveArgs(ref_id=stream.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await an_event_full_days(world, stream)


async def test_a_writer_files_the_event_with_the_streams_owner(world: World) -> None:
    """In the owner's schedule and calendar, where the stream is."""
    bob = await another_user(world)
    stream = await a_stream(world)
    await invite(world, stream_link(stream), bob, level=AccessLevel.WRITER)

    result = await an_event_full_days(world, stream, as_user=bob)

    async with world.uow() as uow:
        time_event_domain = await uow.get_for(TimeEventDomain).load_by_parent(
            world.workspace_ref_id
        )
    assert (
        result.new_schedule_event_full_days.schedule_domain.ref_id
        == (await the_schedule_domain(world)).ref_id
    )
    assert (
        result.new_time_event_full_day_block.time_event_domain.ref_id
        == time_event_domain.ref_id
    )


async def test_a_reader_of_a_stream_adds_nothing_to_it(world: World) -> None:
    """Adding is writing."""
    bob = await another_user(world)
    stream = await a_stream(world)
    await invite(world, stream_link(stream), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await an_event_full_days(world, stream, as_user=bob)
