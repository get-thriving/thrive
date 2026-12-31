"""Tests for loading an event in a day with what hangs off it."""

import pytest
from jupiter.core.apps.schedule.sub.event_in_day.service.load import (
    ScheduleEventInDayLoadService,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_event_in_day,
    event_in_day_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.crown_entity_reader import UnrestrictedCrownEntityReader
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_bare_event_is_loaded(world: World) -> None:
    """With its block and stream, nothing else, and no access asked about."""
    stream = await a_stream(world)
    event = (await an_event_in_day(world, stream)).new_schedule_event_in_day

    async with world.uow() as uow:
        result = await ScheduleEventInDayLoadService().do_it(
            uow,
            world.workspace_ref_id,
            event,
            crown_entity_reader=UnrestrictedCrownEntityReader(uow),
        )

    assert result.schedule_event_in_day == event
    assert result.time_event_in_day_block.owner == event_in_day_link(event)
    assert result.schedule_stream.ref_id == stream.ref_id
    assert (result.note, result.tags, result.contacts, result.location) == (
        None,
        [],
        [],
        None,
    )
    assert result.publish_entity is None
    assert result.access_status is None


async def test_an_event_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """And the access of whoever asks, the publishing left out if told."""
    stream = await a_stream(world)
    event = (await an_event_in_day(world, stream)).new_schedule_event_in_day
    await dress_up(world, event_in_day_link(event), publish=True)

    async with world.uow() as uow:
        result = await ScheduleEventInDayLoadService().do_it(
            uow,
            world.workspace_ref_id,
            event,
            crown_entity_reader=UnrestrictedCrownEntityReader(uow),
            user_ref_id=world.user_ref_id,
        )
        without_publishing = await ScheduleEventInDayLoadService().do_it(
            uow,
            world.workspace_ref_id,
            event,
            crown_entity_reader=UnrestrictedCrownEntityReader(uow),
            include_publish_entity=False,
        )

    assert result.note is not None
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert without_publishing.publish_entity is None


async def test_an_event_without_its_block_is_not_found(world: World) -> None:
    """The block is what puts it on the calendar."""
    stream = await a_stream(world)
    result = await an_event_in_day(world, stream)
    async with world.uow() as uow:
        await uow.get_for(TimeEventInDayBlock).remove(
            world.domain_context(), result.new_time_event_in_day_block.ref_id
        )

    with pytest.raises(EntityNotFoundError, match="time event block"):
        async with world.uow() as uow:
            await ScheduleEventInDayLoadService().do_it(
                uow,
                world.workspace_ref_id,
                result.new_schedule_event_in_day,
                crown_entity_reader=UnrestrictedCrownEntityReader(uow),
            )
