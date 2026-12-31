"""What the schedule repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.schedule.sub.export.root import (
    ScheduleExport,
    ScheduleExportRepository,
)
from jupiter.core.apps.schedule.sub.export.use_case.archive import (
    ScheduleExportArchiveArgs,
    ScheduleExportArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.external_sync_log.entry import (
    ScheduleExternalSyncLogEntry,
    ScheduleExternalSyncLogEntryRepository,
)
from jupiter.core.apps.schedule.sub.external_sync_log.root import (
    ScheduleExternalSyncLog,
)
from jupiter.core.apps.schedule.sub.stream.root import (
    ScheduleStream,
    ScheduleStreamRepository,
)
from jupiter.core.apps.schedule.sub.stream.source import ScheduleStreamSource
from jupiter.core.apps.schedule.sub.stream.use_case.archive import (
    ScheduleStreamArchiveArgs,
    ScheduleStreamArchiveUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_export,
    an_external_stream,
    the_schedule_domain,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def repositories_are(
    world: World, entries: type, exports: type, streams: type
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(ScheduleExternalSyncLogEntry), entries)
        assert isinstance(uow.get_for(ScheduleExport), exports)
        assert isinstance(uow.get_for(ScheduleStream), streams)


async def the_last_sync_log_entries_are_found_newest_first(world: World) -> None:
    """As many as asked for, of that log alone."""
    domain = await the_schedule_domain(world)
    async with world.uow() as uow:
        sync_log = await uow.get_for(ScheduleExternalSyncLog).load_by_parent(
            domain.ref_id
        )
        for hour in (9, 11, 10):
            await uow.get_for(ScheduleExternalSyncLogEntry).create(
                ScheduleExternalSyncLogEntry.new_log_entry(
                    make_domain_context(
                        Timestamp.from_components(2026, 6, 15, hour, 0)
                    ),
                    schedule_external_sync_log_ref_id=sync_log.ref_id,
                    today=ADate.from_str("2026-06-15"),
                    start_of_window=ADate.from_str("2025-01-01"),
                    end_of_window=ADate.from_str("2026-12-31"),
                    sync_even_if_not_modified=False,
                    filter_schedule_stream_ref_id=None,
                )
            )

    async with world.uow() as uow:
        repository = uow.get(ScheduleExternalSyncLogEntryRepository)
        two = await repository.find_last(sync_log.ref_id, 2)
        none = await repository.find_last(sync_log.ref_id, 0)

    assert [entry.created_time.value.hour for entry in two] == [11, 10]
    assert none == []


async def a_limit_out_of_bounds_is_refused(world: World) -> None:
    """Below none or above a thousand."""
    domain = await the_schedule_domain(world)
    async with world.uow() as uow:
        sync_log = await uow.get_for(ScheduleExternalSyncLog).load_by_parent(
            domain.ref_id
        )
        repository = uow.get(ScheduleExternalSyncLogEntryRepository)
        with pytest.raises(InputValidationError):
            await repository.find_last(sync_log.ref_id, -1)
        with pytest.raises(InputValidationError):
            await repository.find_last(sync_log.ref_id, 1001)


async def an_export_is_loaded_by_its_public_id(world: World) -> None:
    """An archived one only when asked for, an unknown one never."""
    export = await an_export(world)
    gone = await an_export(world, name="Gone")
    await world.execute(
        ScheduleExportArchiveUseCase, ScheduleExportArchiveArgs(ref_id=gone.ref_id)
    )

    async with world.uow() as uow:
        repository = uow.get(ScheduleExportRepository)
        loaded = await repository.load_by_guid(export.external_id)
        archived = await repository.load_by_guid(gone.external_id, allow_archived=True)
        with pytest.raises(EntityNotFoundError):
            await repository.load_by_guid(gone.external_id)
        with pytest.raises(EntityNotFoundError):
            await repository.load_by_guid("no-such-export")

    assert loaded.ref_id == export.ref_id
    assert archived.ref_id == gone.ref_id


async def streams_are_counted_by_source(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Archived ones only when asked for, those of another schedule never."""
    await a_stream(world, "Home")
    gone = await a_stream(world, "Gone")
    await an_external_stream(world, monkeypatch)
    await world.execute(
        ScheduleStreamArchiveUseCase, ScheduleStreamArchiveArgs(ref_id=gone.ref_id)
    )
    domain = await the_schedule_domain(world)

    async with world.uow() as uow:
        repository = uow.get(ScheduleStreamRepository)
        active = await repository.count_all_streams_for_domain(domain.ref_id)
        everything = await repository.count_all_streams_for_domain(
            domain.ref_id, allow_archived=True
        )
        by_hand = await repository.count_all_streams_for_domain(
            domain.ref_id, source=ScheduleStreamSource.USER
        )
        followed = await repository.count_all_streams_for_domain(
            domain.ref_id, source=ScheduleStreamSource.EXTERNAL_ICAL
        )
        elsewhere = await repository.count_all_streams_for_domain(EntityId("999"))

    # The workspace starts with a stream of its own.
    assert (active, everything, by_hand, followed, elsewhere) == (3, 4, 2, 1, 0)
