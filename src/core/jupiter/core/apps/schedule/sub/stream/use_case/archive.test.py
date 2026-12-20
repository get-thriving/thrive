"""Tests for archiving a schedule stream."""

import pytest
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.schedule.sub.stream.use_case.archive import (
    ScheduleStreamArchiveArgs,
    ScheduleStreamArchiveUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_event_full_days,
    an_event_in_day,
    an_export,
    an_external_stream,
    events_full_days_of,
    events_in_day_of,
    full_days_block_of,
    in_day_block_of,
    load_export,
    load_stream,
    stream_link,
    the_first_stream,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _archive(
    world: World, stream: ScheduleStream, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        ScheduleStreamArchiveUseCase,
        ScheduleStreamArchiveArgs(ref_id=stream.ref_id),
        as_user=as_user,
    )


async def test_a_stream_is_archived_with_its_events(world: World) -> None:
    """And their time blocks, and what hangs off the stream."""
    stream = await a_stream(world)
    await an_event_in_day(world, stream)
    await an_event_full_days(world, stream)
    await dress_up(world, stream_link(stream), contact=False, location=False)

    await _archive(world, stream)

    assert (await load_stream(world, stream)).archived
    (in_day,) = await events_in_day_of(world, stream)
    (full_days,) = await events_full_days_of(world, stream)
    assert in_day.archived
    assert full_days.archived
    assert (await in_day_block_of(world, in_day)).archived
    assert (await full_days_block_of(world, full_days)).archived
    hanging = await what_hangs_off(world, stream_link(stream))
    assert hanging["tag_links"] == [True]
    assert hanging["notes"] == [True]


async def test_its_exports_let_go_of_it(world: World) -> None:
    """And keep the others."""
    first = await the_first_stream(world)
    stream = await a_stream(world)
    both = await an_export(world, first, stream)

    await _archive(world, stream)

    assert (await load_export(world, both)).schedule_stream_ref_ids == [first.ref_id]


async def test_the_last_stream_made_by_hand_stays(world: World) -> None:
    """Events need a stream to go in."""
    first = await the_first_stream(world)

    with pytest.raises(InputValidationError, match="last user schedule"):
        await _archive(world, first)


async def test_a_followed_calendar_goes_whatever_is_left(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only those made by hand count."""
    followed = await an_external_stream(world, monkeypatch)

    await _archive(world, followed)

    assert (await load_stream(world, followed)).archived


async def test_a_writer_archives_a_shared_stream_but_a_reader_cannot(
    world: World,
) -> None:
    """Archiving needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    stream = await a_stream(world)
    await invite(world, stream_link(stream), bob, level=AccessLevel.READER)
    await invite(world, stream_link(stream), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, stream, as_user=bob)
    await _archive(world, stream, as_user=grace)

    assert (await load_stream(world, stream)).archived
