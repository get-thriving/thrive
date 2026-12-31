"""Tests for archiving an event of whole days."""

import pytest
from jupiter.core.apps.schedule.sub.event_full_days.root import ScheduleEventFullDays
from jupiter.core.apps.schedule.sub.event_full_days.use_case.archive import (
    ScheduleEventFullDaysArchiveArgs,
    ScheduleEventFullDaysArchiveUseCase,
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
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


async def _archive(
    world: World, event: ScheduleEventFullDays, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        ScheduleEventFullDaysArchiveUseCase,
        ScheduleEventFullDaysArchiveArgs(ref_id=event.ref_id),
        as_user=as_user,
    )


async def test_an_event_is_archived_with_all_it_owns(world: World) -> None:
    """Its time block, tags, contacts, location and note."""
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    await dress_up(world, event_full_days_link(event))

    await _archive(world, event)

    (stored,) = await events_full_days_of(world, stream)
    assert stored.archived
    assert (await full_days_block_of(world, stored)).archived
    hanging = await what_hangs_off(world, event_full_days_link(event))
    for kind in ("tag_links", "contact_links", "location_links", "notes"):
        assert hanging[kind] == [True], (kind, hanging)


async def test_an_event_of_a_followed_calendar_is_not_archived_by_hand(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The calendar decides."""
    stream = await a_synced_stream(
        world, monkeypatch, an_ical_full_days_event("a@x", "Synced")
    )
    (event,) = await events_full_days_of(world, stream)

    with pytest.raises(InputValidationError, match="non-user"):
        await _archive(world, event)


async def test_a_writer_archives_one_but_a_reader_cannot(world: World) -> None:
    """Archiving needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    stream = await a_stream(world)
    event = (await an_event_full_days(world, stream)).new_schedule_event_full_days
    await invite(world, event_full_days_link(event), bob, level=AccessLevel.READER)
    await invite(world, event_full_days_link(event), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _archive(world, event, as_user=bob)
    await _archive(world, event, as_user=grace)

    (stored,) = await events_full_days_of(world, stream)
    assert stored.archived
