"""Builders for schedule streams, events and exports, and for the calendars they sync from."""

from dataclasses import dataclass, field

import pytest
import requests
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.apps.schedule.sub.event_full_days.name import (
    ScheduleEventFullDaysName,
)
from jupiter.core.apps.schedule.sub.event_full_days.root import ScheduleEventFullDays
from jupiter.core.apps.schedule.sub.event_full_days.use_case.create import (
    ScheduleEventFullDaysCreateArgs,
    ScheduleEventFullDaysCreateResult,
    ScheduleEventFullDaysCreateUseCase,
)
from jupiter.core.apps.schedule.sub.event_in_day.name import ScheduleEventInDayName
from jupiter.core.apps.schedule.sub.event_in_day.root import ScheduleEventInDay
from jupiter.core.apps.schedule.sub.event_in_day.use_case.create import (
    ScheduleEventInDayCreateArgs,
    ScheduleEventInDayCreateResult,
    ScheduleEventInDayCreateUseCase,
)
from jupiter.core.apps.schedule.sub.export.name import ScheduleExportName
from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.apps.schedule.sub.export.use_case.create import (
    ScheduleExportCreateArgs,
    ScheduleExportCreateUseCase,
)
from jupiter.core.apps.schedule.sub.external_sync_log.entry import (
    ScheduleExternalSyncLogEntry,
)
from jupiter.core.apps.schedule.sub.external_sync_log.root import (
    ScheduleExternalSyncLog,
)
from jupiter.core.apps.schedule.sub.external_sync_log.use_case.do import (
    ScheduleExternalSyncDoArgs,
    ScheduleExternalSyncDoUseCase,
)
from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.schedule.sub.stream.source import ScheduleStreamSource
from jupiter.core.apps.schedule.sub.stream.use_case.create_for_external_ical import (
    ScheduleStreamCreateForExternalIcalArgs,
    ScheduleStreamCreateForExternalIcalUseCase,
)
from jupiter.core.apps.schedule.sub.stream.use_case.create_for_user import (
    ScheduleStreamCreateForUserArgs,
    ScheduleStreamCreateForUserUseCase,
)
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.common.url import URL
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink

CALENDAR_URL = "https://calendar.example.com/team.ics"


def an_ical(name: str = "Team calendar", *events: str) -> str:
    """A calendar, as an external one serves it."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Example//Calendar//EN",
        f"X-WR-CALNAME:{name}",
        *events,
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"


def an_ical_full_days_event(
    uid: str,
    summary: str,
    start: str = "20260615",
    end: str = "20260617",
    *,
    description: str | None = None,
    last_modified: str | None = None,
) -> str:
    """An event of whole days, from the first day up to but without the last."""
    return "\r\n".join(
        [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"SUMMARY:{summary}",
            f"DTSTART;VALUE=DATE:{start}",
            f"DTEND;VALUE=DATE:{end}",
            *([f"DESCRIPTION:{description}"] if description is not None else []),
            *([f"LAST-MODIFIED:{last_modified}"] if last_modified is not None else []),
            "END:VEVENT",
        ]
    )


def an_ical_in_day_event(
    uid: str,
    summary: str,
    start: str = "20260615T090000Z",
    end: str = "20260615T100000Z",
    *,
    description: str | None = None,
    last_modified: str | None = None,
) -> str:
    """An event within a day, at times in UTC."""
    return "\r\n".join(
        [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"SUMMARY:{summary}",
            f"DTSTART:{start}",
            f"DTEND:{end}",
            *([f"DESCRIPTION:{description}"] if description is not None else []),
            *([f"LAST-MODIFIED:{last_modified}"] if last_modified is not None else []),
            "END:VEVENT",
        ]
    )


@dataclass
class _Response:
    status_code: int
    text: str


@dataclass
class ServedIcal:
    """What the calendar server serves, and what it was asked for."""

    text: str
    status_code: int = 200
    fails_with: Exception | None = None
    asked_for: list[str] = field(default_factory=list)

    def get(self, url: str, timeout: int) -> _Response:
        """Serve the calendar, as requests.get would."""
        self.asked_for.append(url)
        if self.fails_with is not None:
            raise self.fails_with
        return _Response(status_code=self.status_code, text=self.text)


def serve_ical(
    monkeypatch: pytest.MonkeyPatch,
    text: str | None = None,
    *,
    status_code: int = 200,
    fails_with: Exception | None = None,
) -> ServedIcal:
    """Stand in for the calendar server, instead of going to the network."""
    served = ServedIcal(
        text=text if text is not None else an_ical(),
        status_code=status_code,
        fails_with=fails_with,
    )
    monkeypatch.setattr(requests, "get", served.get)
    return served


def stream_link(stream: ScheduleStream) -> EntityLink:
    """The link to a schedule stream, as what hangs off it refers to it."""
    return EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream.ref_id)


def event_in_day_link(event: ScheduleEventInDay) -> EntityLink:
    """The link to an event in a day."""
    return EntityLink.std(NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value, event.ref_id)


def event_full_days_link(event: ScheduleEventFullDays) -> EntityLink:
    """The link to an event of whole days."""
    return EntityLink.std(
        NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK.value, event.ref_id
    )


def export_link(export: ScheduleExport) -> EntityLink:
    """The link to a schedule export."""
    return EntityLink.std(NamedEntityTag.SCHEDULE_EXPORT.value, export.ref_id)


async def the_schedule_domain(
    world: World, workspace_ref_id: EntityId | None = None
) -> ScheduleDomain:
    """The schedule domain of a workspace, the world's by default."""
    async with world.uow() as uow:
        return await uow.get_for(ScheduleDomain).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )


async def streams_of(
    world: World, workspace_ref_id: EntityId | None = None
) -> list[ScheduleStream]:
    """All the streams of a workspace, archived ones too, oldest first."""
    domain = await the_schedule_domain(world, workspace_ref_id)
    async with world.uow() as uow:
        streams = await uow.get_for(ScheduleStream).find_all_generic(
            parent_ref_id=domain.ref_id, allow_archived=True
        )
    return sorted(streams, key=lambda stream: stream.ref_id.as_int())


async def the_first_stream(
    world: World, workspace_ref_id: EntityId | None = None
) -> ScheduleStream:
    """The stream a workspace starts with."""
    return (await streams_of(world, workspace_ref_id))[0]


async def a_stream(
    world: World,
    name: str = "Work",
    color: ScheduleStreamColor = ScheduleStreamColor.BLUE,
    *,
    as_user: EntityId | None = None,
) -> ScheduleStream:
    """A new stream of events made by hand."""
    result = await world.execute(
        ScheduleStreamCreateForUserUseCase,
        ScheduleStreamCreateForUserArgs(name=ScheduleStreamName(name), color=color),
        as_user=as_user,
    )
    return result.new_schedule_stream


async def an_external_stream(
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    ical: str | None = None,
    *,
    as_user: EntityId | None = None,
) -> ScheduleStream:
    """A new stream that follows an external calendar, served as given."""
    serve_ical(monkeypatch, ical)
    result = await world.execute(
        ScheduleStreamCreateForExternalIcalUseCase,
        ScheduleStreamCreateForExternalIcalArgs(
            source_ical_url=URL(CALENDAR_URL), color=ScheduleStreamColor.GREEN
        ),
        as_user=as_user,
    )
    stream = result.new_schedule_stream
    assert stream.source == ScheduleStreamSource.EXTERNAL_ICAL
    return stream


async def an_event_in_day(
    world: World,
    stream: ScheduleStream,
    name: str = "Stand-up",
    start_date: str = "2026-06-15",
    *,
    buffer_before_mins: int | None = None,
    buffer_after_mins: int | None = None,
    as_user: EntityId | None = None,
) -> ScheduleEventInDayCreateResult:
    """An event of an hour at nine in a stream, with its block."""
    return await world.execute(
        ScheduleEventInDayCreateUseCase,
        ScheduleEventInDayCreateArgs(
            schedule_stream_ref_id=stream.ref_id,
            name=ScheduleEventInDayName(name),
            start_date=ADate.from_str(start_date),
            start_time_in_day=TimeInDay.from_parts(9, 0),
            duration_mins=60,
            buffer_before_mins=buffer_before_mins,
            buffer_after_mins=buffer_after_mins,
        ),
        as_user=as_user,
    )


async def an_event_full_days(
    world: World,
    stream: ScheduleStream,
    name: str = "Conference",
    start_date: str = "2026-06-15",
    duration_days: int = 2,
    *,
    as_user: EntityId | None = None,
) -> ScheduleEventFullDaysCreateResult:
    """An event of whole days in a stream, with its block."""
    return await world.execute(
        ScheduleEventFullDaysCreateUseCase,
        ScheduleEventFullDaysCreateArgs(
            schedule_stream_ref_id=stream.ref_id,
            name=ScheduleEventFullDaysName(name),
            start_date=ADate.from_str(start_date),
            duration_days=duration_days,
        ),
        as_user=as_user,
    )


async def an_export(
    world: World,
    *streams: ScheduleStream,
    name: str = "Shared calendar",
    as_user: EntityId | None = None,
) -> ScheduleExport:
    """An export of some streams, the first one of the world by default."""
    stream_ref_ids = [stream.ref_id for stream in streams] or [
        (await the_first_stream(world)).ref_id
    ]
    result = await world.execute(
        ScheduleExportCreateUseCase,
        ScheduleExportCreateArgs(
            name=ScheduleExportName(name), schedule_stream_ref_ids=stream_ref_ids
        ),
        as_user=as_user,
    )
    return result.new_schedule_export


async def load_stream(world: World, stream: ScheduleStream) -> ScheduleStream:
    """A stream as stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(ScheduleStream).load_by_id(
            stream.ref_id, allow_archived=True
        )


async def load_export(world: World, export: ScheduleExport) -> ScheduleExport:
    """An export as stored now, archived or not."""
    async with world.uow() as uow:
        return await uow.get_for(ScheduleExport).load_by_id(
            export.ref_id, allow_archived=True
        )


async def events_in_day_of(
    world: World, stream: ScheduleStream
) -> list[ScheduleEventInDay]:
    """The events in a day of a stream, archived ones too, by name."""
    async with world.uow() as uow:
        events = await uow.get_for(ScheduleEventInDay).find_all_generic(
            parent_ref_id=stream.schedule_domain.ref_id,
            allow_archived=True,
            schedule_stream_ref_id=stream.ref_id,
        )
    return sorted(events, key=lambda event: str(event.name))


async def events_full_days_of(
    world: World, stream: ScheduleStream
) -> list[ScheduleEventFullDays]:
    """The events of whole days of a stream, archived ones too, by name."""
    async with world.uow() as uow:
        events = await uow.get_for(ScheduleEventFullDays).find_all_generic(
            parent_ref_id=stream.schedule_domain.ref_id,
            allow_archived=True,
            schedule_stream_ref_id=stream.ref_id,
        )
    return sorted(events, key=lambda event: str(event.name))


async def in_day_block_of(
    world: World, event: ScheduleEventInDay
) -> TimeEventInDayBlock:
    """The time block of an event in a day, archived or not."""
    async with world.uow() as uow:
        (block,) = await uow.get_for(TimeEventInDayBlock).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=event_in_day_link(event)
        )
    return block


async def full_days_block_of(
    world: World, event: ScheduleEventFullDays
) -> TimeEventFullDaysBlock:
    """The time block of an event of whole days, archived or not."""
    async with world.uow() as uow:
        (block,) = await uow.get_for(TimeEventFullDaysBlock).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=event_full_days_link(event)
        )
    return block


async def sync(
    world: World,
    *,
    today: str | None = None,
    even_if_not_modified: bool = False,
    streams: list[ScheduleStream] | None = None,
    as_user: EntityId | None = None,
) -> None:
    """Sync the external streams of the world's workspace with their calendars."""
    await world.execute(
        ScheduleExternalSyncDoUseCase,
        ScheduleExternalSyncDoArgs(
            today=ADate.from_str(today) if today is not None else None,
            sync_even_if_not_modified=even_if_not_modified,
            filter_schedule_stream_ref_id=(
                [stream.ref_id for stream in streams] if streams is not None else None
            ),
        ),
        as_user=as_user,
    )


async def sync_log_entries_of(
    world: World, workspace_ref_id: EntityId | None = None
) -> list[ScheduleExternalSyncLogEntry]:
    """The entries of the sync log of a workspace, oldest first."""
    domain = await the_schedule_domain(world, workspace_ref_id)
    async with world.uow() as uow:
        sync_log = await uow.get_for(ScheduleExternalSyncLog).load_by_parent(
            domain.ref_id
        )
        entries = await uow.get_for(ScheduleExternalSyncLogEntry).find_all(
            sync_log.ref_id
        )
    return sorted(entries, key=lambda entry: entry.ref_id.as_int())


async def a_synced_stream(
    world: World, monkeypatch: pytest.MonkeyPatch, *events: str
) -> ScheduleStream:
    """A stream that follows a calendar with these events, synced once."""
    stream = await an_external_stream(world, monkeypatch, an_ical("Team", *events))
    await sync(world)
    return await load_stream(world, stream)
