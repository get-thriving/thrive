"""Tests for removing a schedule stream."""

import pytest
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.schedule.sub.stream.use_case.archive import (
    ScheduleStreamArchiveArgs,
    ScheduleStreamArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.stream.use_case.remove import (
    ScheduleStreamRemoveArgs,
    ScheduleStreamRemoveUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_event_full_days,
    an_event_in_day,
    an_export,
    events_full_days_of,
    events_in_day_of,
    load_export,
    stream_link,
    streams_of,
    the_first_stream,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _remove(
    world: World, stream: ScheduleStream, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        ScheduleStreamRemoveUseCase,
        ScheduleStreamRemoveArgs(ref_id=stream.ref_id),
        as_user=as_user,
    )


async def test_a_stream_is_removed_with_its_events(world: World) -> None:
    """And their time blocks, and what hangs off the stream."""
    stream = await a_stream(world)
    await an_event_in_day(world, stream)
    await an_event_full_days(world, stream)
    await dress_up(world, stream_link(stream), contact=False, location=False)

    await _remove(world, stream)

    assert [s.ref_id for s in await streams_of(world)] == [
        (await the_first_stream(world)).ref_id
    ]
    assert await events_in_day_of(world, stream) == []
    assert await events_full_days_of(world, stream) == []
    async with world.uow() as uow:
        assert (
            await uow.get_for(TimeEventInDayBlock).find_all_generic(
                parent_ref_id=None, allow_archived=True
            )
            == []
        )
        assert (
            await uow.get_for(TimeEventFullDaysBlock).find_all_generic(
                parent_ref_id=None, allow_archived=True
            )
            == []
        )
    hanging = await what_hangs_off(world, stream_link(stream))
    assert all(found == [] for found in hanging.values()), hanging


async def test_its_exports_let_go_of_it(world: World) -> None:
    """And keep the others."""
    first = await the_first_stream(world)
    stream = await a_stream(world)
    both = await an_export(world, first, stream)
    only_first = await an_export(world, first, name="Only the first")

    await _remove(world, stream)

    assert (await load_export(world, both)).schedule_stream_ref_ids == [first.ref_id]
    assert (await load_export(world, only_first)).schedule_stream_ref_ids == [
        first.ref_id
    ]


async def test_the_last_stream_made_by_hand_stays(world: World) -> None:
    """Events need a stream to go in."""
    first = await the_first_stream(world)

    with pytest.raises(InputValidationError, match="last user schedule"):
        await _remove(world, first)


async def test_an_archived_stream_is_removed_too(world: World) -> None:
    """It does not count among those left."""
    stream = await a_stream(world)
    await world.execute(
        ScheduleStreamArchiveUseCase, ScheduleStreamArchiveArgs(ref_id=stream.ref_id)
    )

    await _remove(world, stream)

    assert len(await streams_of(world)) == 1


async def test_a_writer_removes_a_shared_stream_but_a_reader_cannot(
    world: World,
) -> None:
    """Removing needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    stream = await a_stream(world)
    await invite(world, stream_link(stream), bob, level=AccessLevel.READER)
    await invite(world, stream_link(stream), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, stream, as_user=bob)
    await _remove(world, stream, as_user=grace)

    assert len(await streams_of(world)) == 1
