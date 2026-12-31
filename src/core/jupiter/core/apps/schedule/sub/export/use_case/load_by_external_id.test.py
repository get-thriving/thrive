"""Tests for loading a schedule export by its public id, as anyone does."""

import pytest
from jupiter.core.apps.schedule.sub.event_in_day.use_case.archive import (
    ScheduleEventInDayArchiveArgs,
    ScheduleEventInDayArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.apps.schedule.sub.export.use_case.archive import (
    ScheduleExportArchiveArgs,
    ScheduleExportArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.export.use_case.load_by_external_id import (
    ScheduleExportLoadByExternalIdArgs,
    ScheduleExportLoadByExternalIdResult,
    ScheduleExportLoadByExternalIdUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_event_full_days,
    an_event_in_day,
    an_export,
    event_full_days_link,
    event_in_day_link,
    the_first_stream,
)
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.locations.sub.location.use_case.archive import (
    LocationArchiveArgs,
    LocationArchiveUseCase,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World, export: ScheduleExport | str
) -> ScheduleExportLoadByExternalIdResult:
    external_id = export if isinstance(export, str) else export.external_id
    return await world.execute(
        ScheduleExportLoadByExternalIdUseCase,
        ScheduleExportLoadByExternalIdArgs(external_id=external_id),
        as_user=AS_GUEST,
    )


async def test_anyone_loads_the_events_of_the_exported_streams(world: World) -> None:
    """Stream by stream, each event with its block, tags, place and owner."""
    first = await the_first_stream(world)
    work = await a_stream(world)
    stand_up = (await an_event_in_day(world, work)).new_schedule_event_in_day
    conference = (await an_event_full_days(world, work)).new_schedule_event_full_days
    await dress_up(world, event_in_day_link(stand_up))
    await an_event_in_day(world, first, "Dentist")
    export = await an_export(world, work)

    result = await _load(world, export)

    assert result.export.ref_id == export.ref_id
    (entry,) = result.entries
    assert entry.schedule_stream.ref_id == work.ref_id
    (in_day,) = entry.schedule_event_in_day_entries
    assert in_day.event.ref_id == stand_up.ref_id
    assert in_day.time_event.duration_mins == 60
    assert [str(tag.name) for tag in in_day.tags] == ["home"]
    assert in_day.location is not None
    assert in_day.owner.ref_id == world.user_ref_id
    assert in_day.stream.ref_id == work.ref_id
    (full_days,) = entry.schedule_event_full_days_entries
    assert full_days.event.ref_id == conference.ref_id
    assert full_days.time_event.duration_days == 2
    assert full_days.tags == []
    assert full_days.location is None


async def test_each_stream_of_an_export_has_its_own_entry(world: World) -> None:
    """In the order of the export, even an empty one."""
    first = await the_first_stream(world)
    work = await a_stream(world, "Office")
    await an_event_full_days(world, first, "Holiday")
    await dress_up(
        world,
        event_full_days_link(
            (await an_event_full_days(world, work)).new_schedule_event_full_days
        ),
        contact=False,
        note=False,
    )
    export = await an_export(world, first, work, await a_stream(world, "Empty"))

    result = await _load(world, export)

    assert [entry.schedule_stream.ref_id for entry in result.entries] == (
        export.schedule_stream_ref_ids
    )
    by_stream = {str(entry.schedule_stream.name): entry for entry in result.entries}
    assert set(by_stream) == {str(first.name), "Office", "Empty"}
    first_entry = by_stream[str(first.name)]
    assert [
        str(e.event.name) for e in first_entry.schedule_event_full_days_entries
    ] == ["Holiday"]
    (conference,) = by_stream["Office"].schedule_event_full_days_entries
    assert [str(tag.name) for tag in conference.tags] == ["home"]
    assert conference.location is not None
    assert by_stream["Empty"].schedule_event_in_day_entries == []
    assert by_stream["Empty"].schedule_event_full_days_entries == []


async def test_archived_events_are_left_out(world: World) -> None:
    """Only what is on the calendar now."""
    work = await a_stream(world)
    stand_up = (await an_event_in_day(world, work)).new_schedule_event_in_day
    await an_event_in_day(world, work, "Retro")
    await world.execute(
        ScheduleEventInDayArchiveUseCase,
        ScheduleEventInDayArchiveArgs(ref_id=stand_up.ref_id),
    )
    export = await an_export(world, work)

    (entry,) = (await _load(world, export)).entries

    assert [str(e.event.name) for e in entry.schedule_event_in_day_entries] == ["Retro"]


async def test_an_archived_or_unknown_export_is_not_found(world: World) -> None:
    """Archiving an export takes its link down."""
    export = await an_export(world)
    await world.execute(
        ScheduleExportArchiveUseCase, ScheduleExportArchiveArgs(ref_id=export.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, export)
    with pytest.raises(EntityNotFoundError):
        await _load(world, "not-an-export")


async def test_an_event_whose_location_was_archived_has_none(world: World) -> None:
    """Its link is left empty."""
    work = await a_stream(world)
    stand_up = (await an_event_in_day(world, work)).new_schedule_event_in_day
    await dress_up(world, event_in_day_link(stand_up), contact=False, note=False)
    async with world.uow() as uow:
        [link] = await uow.get_for(LocationLink).find_all_generic(
            allow_archived=False, owner=[event_in_day_link(stand_up)]
        )
    await world.execute(
        LocationArchiveUseCase,
        LocationArchiveArgs(ref_id=link.locations_ref_ids[0]),
    )
    export = await an_export(world, work)

    (entry,) = (await _load(world, export)).entries

    (in_day,) = entry.schedule_event_in_day_entries
    assert in_day.location is None
    assert [str(tag.name) for tag in in_day.tags] == ["home"]
