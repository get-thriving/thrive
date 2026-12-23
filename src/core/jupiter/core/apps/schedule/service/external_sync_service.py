"""The service which syncs external calendars with jupiter."""

import datetime
from typing import Final, TypeVar, cast

import recurring_ical_events
import requests
from icalendar import Calendar
from icalendar.cal import Component
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.apps.schedule.sub.event_full_days.name import (
    ScheduleEventFullDaysName,
)
from jupiter.core.apps.schedule.sub.event_full_days.root import ScheduleEventFullDays
from jupiter.core.apps.schedule.sub.event_in_day.name import ScheduleEventInDayName
from jupiter.core.apps.schedule.sub.event_in_day.root import ScheduleEventInDay
from jupiter.core.apps.schedule.sub.external_sync_log.entry import (
    ScheduleExternalSyncLogEntry,
)
from jupiter.core.apps.schedule.sub.external_sync_log.external_uid import (
    ScheduleExternalUid,
)
from jupiter.core.apps.schedule.sub.external_sync_log.root import (
    ScheduleExternalSyncLog,
)
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.schedule.sub.stream.source import ScheduleStreamSource
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.notes.content_block import (
    CorrelationId,
    OneOfNoteContentBlock,
    ParagraphBlock,
)
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    MAX_DURATION_MINS,
    TimeEventInDayBlock,
)
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.common.url import URL
from jupiter.core.crown_entity_writer import CrownEntityWriter
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import CrownEntity, NoFilter
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.realm.realm import RealmCodecRegistry, RealmDecodingError
from jupiter.framework.storage.repository import DomainStorageEngine, DomainUnitOfWork
from jupiter.framework.time_provider import TimeProvider
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver

_CrownEntityT = TypeVar("_CrownEntityT", bound=CrownEntity)
_ScheduleEventT = TypeVar("_ScheduleEventT", ScheduleEventFullDays, ScheduleEventInDay)


def _is_a_date(value: datetime.date | datetime.datetime) -> bool:
    """Whether an iCal value is a date, not a time."""
    return not isinstance(value, datetime.datetime)


def _start_day(value: datetime.date | datetime.datetime) -> datetime.date:
    """The day an event starts on."""
    if isinstance(value, datetime.datetime):
        return value.date()
    return value


def _end_day(
    value: datetime.date | datetime.datetime, start_day: datetime.date
) -> datetime.date:
    """The day after the last one an event takes, as an iCal DTEND date is.

    An end at a time takes that day in, unless it is midnight. An event takes
    at least its first day.
    """
    if isinstance(value, datetime.datetime):
        end_day = value.date()
        if value.time() != datetime.time(0):
            end_day += datetime.timedelta(days=1)
    else:
        end_day = value
    return max(end_day, start_day + datetime.timedelta(days=1))


class ScheduleExternalSyncService:
    """The service which syncs external calendars with jupiter."""

    _time_provider: Final[TimeProvider]
    _realm_codec_registry: Final[RealmCodecRegistry]
    _domain_storage_engine: Final[DomainStorageEngine]
    _crown_entity_writer: Final[CrownEntityWriter]

    def __init__(
        self,
        time_provider: TimeProvider,
        realm_codec_registry: RealmCodecRegistry,
        domain_storage_engine: DomainStorageEngine,
        crown_entity_writer: CrownEntityWriter,
    ) -> None:
        """Constructor."""
        self._time_provider = time_provider
        self._realm_codec_registry = realm_codec_registry
        self._domain_storage_engine = domain_storage_engine
        self._crown_entity_writer = crown_entity_writer

    async def do_it(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        workspace: Workspace,
        user: User,
        today: ADate,
        sync_even_if_not_modified: bool,
        filter_schedule_stream_ref_id: list[EntityId] | None,
    ) -> None:
        """Execute the sync action."""
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            schedule_domain = await uow.get_for(ScheduleDomain).load_by_parent(
                workspace.ref_id
            )
            time_event_domain = await uow.get_for(TimeEventDomain).load_by_parent(
                workspace.ref_id
            )
            note_collection = await uow.get_for(NoteCollection).load_by_parent(
                workspace.ref_id
            )

            sync_log = await uow.get_for(ScheduleExternalSyncLog).load_by_parent(
                schedule_domain.ref_id
            )

            start_of_window, end_of_window = self._build_processing_window(today)
            sync_log_entry = ScheduleExternalSyncLogEntry.new_log_entry(
                ctx,
                schedule_external_sync_log_ref_id=sync_log.ref_id,
                today=today,
                start_of_window=start_of_window,
                end_of_window=end_of_window,
                sync_even_if_not_modified=sync_even_if_not_modified,
                filter_schedule_stream_ref_id=filter_schedule_stream_ref_id,
            )
            sync_log_entry = await uow.get_for(ScheduleExternalSyncLogEntry).create(
                sync_log_entry
            )

            schedule_streams = await uow.get_for(ScheduleStream).find_all_generic(
                parent_ref_id=schedule_domain.ref_id,
                allow_archived=False,
                source=ScheduleStreamSource.EXTERNAL_ICAL,
                ref_id=filter_schedule_stream_ref_id or NoFilter(),
            )

            all_time_event_full_days_blocks_raw = await uow.get_for(
                TimeEventFullDaysBlock
            ).find_all_generic(
                parent_ref_id=time_event_domain.ref_id,
                allow_archived=False,
            )
            all_time_event_full_days_blocks = [
                block
                for block in all_time_event_full_days_blocks_raw
                if block.owner.the_type
                == NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK.value
            ]
            all_time_event_full_days_blocks_by_source_entity_ref_id = {
                block.owner.ref_id: block for block in all_time_event_full_days_blocks
            }

            all_time_event_in_day_blocks = await uow.get_for(
                TimeEventInDayBlock
            ).find_all_generic(
                parent_ref_id=time_event_domain.ref_id,
                allow_archived=False,
            )
            all_time_event_in_day_blocks_by_source_entity_ref_id = {
                block.owner.ref_id: block
                for block in all_time_event_in_day_blocks
                if block.owner.the_type == NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value
            }

            all_notes_for_dull_days = await uow.get(
                NoteRepository
            ).find_all_for_note_collection(
                note_collection_ref_id=note_collection.ref_id,
                allow_archived=False,
                filter_owner_types=[
                    NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK.value,
                ],
            )
            all_notes_for_dull_days_by_source_entity_ref_id = {
                note.owner.ref_id: note for note in all_notes_for_dull_days
            }

            all_notes_for_in_day = await uow.get(
                NoteRepository
            ).find_all_for_note_collection(
                note_collection_ref_id=note_collection.ref_id,
                allow_archived=False,
                filter_owner_types=[NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value],
            )
            all_notes_for_in_day_by_source_entity_ref_id = {
                note.owner.ref_id: note for note in all_notes_for_in_day
            }

        for schedule_stream in schedule_streams:
            sync_log_entry = await self._process_schedule_stream(
                ctx,
                today,
                start_of_window,
                end_of_window,
                sync_even_if_not_modified,
                progress_reporter,
                schedule_domain,
                time_event_domain,
                note_collection,
                all_time_event_full_days_blocks_by_source_entity_ref_id,
                all_time_event_in_day_blocks_by_source_entity_ref_id,
                all_notes_for_dull_days_by_source_entity_ref_id,
                all_notes_for_in_day_by_source_entity_ref_id,
                schedule_stream,
                sync_log_entry,
                user,
            )

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            sync_log_entry = sync_log_entry.close(ctx)
            sync_log_entry = await uow.get_for(ScheduleExternalSyncLogEntry).save(
                sync_log_entry
            )

    async def _process_schedule_stream(
        self,
        ctx: DomainContext,
        today: ADate,
        start_of_window: ADate,
        end_of_window: ADate,
        sync_even_if_not_modified: bool,
        progress_reporter: ProgressReporter,
        schedule_domain: ScheduleDomain,
        time_event_domain: TimeEventDomain,
        note_collection: NoteCollection,
        all_time_event_full_days_blocks_by_source_entity_ref_id: dict[
            EntityId, TimeEventFullDaysBlock
        ],
        all_time_event_in_day_blocks_by_source_entity_ref_id: dict[
            EntityId, TimeEventInDayBlock
        ],
        all_notes_for_dull_days_by_source_entity_ref_id: dict[EntityId, Note],
        all_notes_for_in_day_by_source_entity_ref_id: dict[EntityId, Note],
        schedule_stream: ScheduleStream,
        sync_log_entry: ScheduleExternalSyncLogEntry,
        user: User,
    ) -> ScheduleExternalSyncLogEntry:
        """Process a schedule stream."""
        # Step 1: Fetch the iCal
        try:
            async with progress_reporter.section("Processing stream"):
                calendar = self._retrieve_calendar_ical(schedule_stream)

                # Step 2: Update the schedule stream. Not every calendar names
                # itself, and one that does not keeps the name it has.
                calendar_name = calendar.get("X-WR-CALNAME")
                schedule_stream = schedule_stream.update(
                    ctx,
                    name=(
                        UpdateAction.change_to(
                            self._realm_codec_registry.db_decode(
                                ScheduleStreamName, str(calendar_name)
                            )
                        )
                        if calendar_name is not None
                        else UpdateAction.do_nothing()
                    ),
                    color=UpdateAction.do_nothing(),
                )
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    await uow.get_for(ScheduleStream).save(schedule_stream)
                    await progress_reporter.mark_updated(schedule_stream)

                sync_log_entry = sync_log_entry.add_entity(ctx, schedule_stream)

            newly_created_schedule_full_days: set[EntityId] = set()
            newly_created_schedule_in_day: set[EntityId] = set()

            # Step 3: Process the events
            async with progress_reporter.section("Adding and updating events"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    all_full_days_events = await uow.get_for(
                        ScheduleEventFullDays
                    ).find_all_generic(
                        parent_ref_id=schedule_domain.ref_id,
                        allow_archived=False,
                        schedule_stream_ref_id=schedule_stream.ref_id,
                    )
                    all_in_day_events = await uow.get_for(
                        ScheduleEventInDay
                    ).find_all_generic(
                        parent_ref_id=schedule_domain.ref_id,
                        allow_archived=False,
                        schedule_stream_ref_id=schedule_stream.ref_id,
                    )

                all_full_days_events_by_external_uid = {
                    event.external_uid: event for event in all_full_days_events
                }
                all_in_day_events_by_external_uid = {
                    event.external_uid: event for event in all_in_day_events
                }

                processed_events_external_uids = set()

                all_events = recurring_ical_events.of(calendar).between(
                    start_of_window.the_date, end_of_window.the_date
                )

                # What the calendar itself says, which the expansion loses: a
                # start on a date (the expansion makes it midnight), and which
                # events recur (it gives every occurrence a RECURRENCE-ID).
                date_start_uids, recurring_uids = self._scan_calendar(calendar)

                for event in all_events:
                    if (
                        "SUMMARY" not in event
                        or not str(event["SUMMARY"]).strip()
                        or "UID" not in event
                        or "DTSTART" not in event
                        or "DTEND" not in event
                    ):
                        # Skipping events that are malformed
                        continue

                    event_uid_base = self._realm_codec_registry.db_decode(
                        ScheduleExternalUid, event["UID"].to_ical().decode()
                    )
                    is_full_days = (
                        event_uid_base.the_uid in date_start_uids
                        or _is_a_date(event["DTSTART"].dt)
                        or _is_a_date(event["DTEND"].dt)
                    )

                    if is_full_days:
                        # Full day event: on dates, or from a date to a time.
                        event_name = self._realm_codec_registry.db_decode(
                            ScheduleEventFullDaysName, event["SUMMARY"]
                        )
                        start_day = _start_day(event["DTSTART"].dt)
                        start_date = self._realm_codec_registry.db_decode(
                            ADate, start_day
                        )
                        end_date = self._realm_codec_registry.db_decode(
                            ADate, _end_day(event["DTEND"].dt, start_day)
                        )
                        uid, legacy_uid = self._external_uids(
                            event, event_uid_base, str(start_date), recurring_uids
                        )
                        rekeyed = await self._adopt_by_legacy_uid(
                            ctx,
                            ScheduleEventFullDays,
                            all_full_days_events_by_external_uid,
                            uid,
                            legacy_uid,
                        )
                        if rekeyed:
                            processed_events_external_uids.add(legacy_uid)
                        last_modified = None
                        if "LAST-MODIFIED" in event:
                            last_modified = self._realm_codec_registry.db_decode(
                                Timestamp, event["LAST-MODIFIED"].dt
                            )
                        description = (
                            str(event["DESCRIPTION"])
                            if "DESCRIPTION" in event
                            else None
                        )

                        if uid not in all_full_days_events_by_external_uid:
                            async with (
                                self._domain_storage_engine.get_unit_of_work() as uow
                            ):
                                schedule_event_full_days = ScheduleEventFullDays.new_schedule_full_days_block_from_external_ical(
                                    ctx,
                                    schedule_domain_ref_id=schedule_domain.ref_id,
                                    schedule_stream_ref_id=schedule_stream.ref_id,
                                    name=event_name,
                                    external_uid=uid,
                                )

                                schedule_event_full_days = (
                                    await self._create_schedule_crown_entity(
                                        ctx,
                                        uow,
                                        progress_reporter,
                                        schedule_event_full_days,
                                        user,
                                    )
                                )
                                await progress_reporter.mark_created(
                                    schedule_event_full_days
                                )
                                newly_created_schedule_full_days.add(
                                    schedule_event_full_days.ref_id
                                )

                                time_event_full_days_block = TimeEventFullDaysBlock.new_time_event_for_schedule_event(
                                    ctx,
                                    time_event_domain_ref_id=time_event_domain.ref_id,
                                    schedule_event_ref_id=schedule_event_full_days.ref_id,
                                    start_date=start_date,
                                    duration_days=end_date.days_since(start_date),
                                )
                                time_event_full_days_block = await uow.get_for(
                                    TimeEventFullDaysBlock
                                ).create(time_event_full_days_block)

                                if description is not None:
                                    note_content: list[OneOfNoteContentBlock] = [
                                        ParagraphBlock(
                                            kind="paragraph",
                                            correlation_id=CorrelationId("0"),
                                            text=description,
                                        )
                                    ]
                                    note: Note | None = Note.new_note(
                                        ctx,
                                        note_collection_ref_id=note_collection.ref_id,
                                        owner=EntityLink.std(
                                            NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK.value,
                                            schedule_event_full_days.ref_id,
                                        ),
                                        content=note_content,
                                    )
                                    note = await uow.get_for(Note).create(
                                        cast(Note, note)
                                    )
                                    all_notes_for_dull_days_by_source_entity_ref_id[
                                        schedule_event_full_days.ref_id
                                    ] = note

                                all_full_days_events.append(schedule_event_full_days)
                                all_full_days_events_by_external_uid[uid] = (
                                    schedule_event_full_days
                                )
                                all_time_event_full_days_blocks_by_source_entity_ref_id[
                                    schedule_event_full_days.ref_id
                                ] = time_event_full_days_block
                                sync_log_entry = sync_log_entry.add_entity(
                                    ctx, schedule_event_full_days
                                )
                        elif (
                            rekeyed
                            or sync_even_if_not_modified
                            or (last_modified is None)
                            or (
                                last_modified
                                > all_full_days_events_by_external_uid[
                                    uid
                                ].last_modified_time
                            )
                        ):
                            async with (
                                self._domain_storage_engine.get_unit_of_work() as uow
                            ):
                                schedule_event_full_days = (
                                    all_full_days_events_by_external_uid[uid]
                                )
                                schedule_event_full_days = (
                                    schedule_event_full_days.update(
                                        ctx,
                                        name=UpdateAction.change_to(event_name),
                                    )
                                )
                                await uow.get_for(ScheduleEventFullDays).save(
                                    schedule_event_full_days
                                )
                                await progress_reporter.mark_updated(
                                    schedule_event_full_days
                                )

                                time_event_full_days_block = all_time_event_full_days_blocks_by_source_entity_ref_id[
                                    schedule_event_full_days.ref_id
                                ]
                                time_event_full_days_block = time_event_full_days_block.update_for_schedule_event(
                                    ctx,
                                    start_date=UpdateAction.change_to(start_date),
                                    duration_days=UpdateAction.change_to(
                                        end_date.days_since(start_date)
                                    ),
                                )
                                await uow.get_for(TimeEventFullDaysBlock).save(
                                    time_event_full_days_block
                                )

                                if description is not None:
                                    note = all_notes_for_dull_days_by_source_entity_ref_id.get(
                                        schedule_event_full_days.ref_id, None
                                    )
                                    if note is None:
                                        note_content = [
                                            ParagraphBlock(
                                                kind="paragraph",
                                                correlation_id=CorrelationId("0"),
                                                text=description,
                                            )
                                        ]
                                        note = Note.new_note(
                                            ctx,
                                            note_collection_ref_id=note_collection.ref_id,
                                            owner=EntityLink.std(
                                                NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK.value,
                                                schedule_event_full_days.ref_id,
                                            ),
                                            content=note_content,
                                        )
                                        note = await uow.get_for(Note).create(note)
                                        all_notes_for_dull_days_by_source_entity_ref_id[
                                            schedule_event_full_days.ref_id
                                        ] = note
                                    else:
                                        note_content = [
                                            ParagraphBlock(
                                                kind="paragraph",
                                                correlation_id=CorrelationId("0"),
                                                text=description,
                                            )
                                        ]
                                        note = note.update(
                                            ctx,
                                            content=UpdateAction.change_to(
                                                note_content
                                            ),
                                        )
                                        await uow.get_for(Note).save(note)
                                else:
                                    note = all_notes_for_dull_days_by_source_entity_ref_id.get(
                                        schedule_event_full_days.ref_id, None
                                    )
                                    if note is not None:
                                        # We don't archive right now, but just blank the content. We don't have a
                                        # good story on archival and de-archival right now.
                                        note_content = [
                                            ParagraphBlock(
                                                kind="paragraph",
                                                correlation_id=CorrelationId("0"),
                                                text="",
                                            )
                                        ]
                                        note = note.update(
                                            ctx,
                                            content=UpdateAction.change_to(
                                                note_content
                                            ),
                                        )
                                        await uow.get_for(Note).save(note)

                                if (
                                    schedule_event_full_days.ref_id
                                    not in newly_created_schedule_full_days
                                ):
                                    sync_log_entry = sync_log_entry.add_entity(
                                        ctx, schedule_event_full_days
                                    )

                        processed_events_external_uids.add(uid)
                    else:
                        # In-day event
                        in_day_name = self._realm_codec_registry.db_decode(
                            ScheduleEventInDayName, event["SUMMARY"]
                        )
                        # icalendar makes everything UTC so we don't need to.
                        start_time = self._realm_codec_registry.db_decode(
                            Timestamp, event["DTSTART"].dt
                        )
                        end_time = self._realm_codec_registry.db_decode(
                            Timestamp, event["DTEND"].dt
                        )
                        uid, legacy_uid = self._external_uids(
                            event, event_uid_base, str(start_time), recurring_uids
                        )
                        rekeyed = await self._adopt_by_legacy_uid(
                            ctx,
                            ScheduleEventInDay,
                            all_in_day_events_by_external_uid,
                            uid,
                            legacy_uid,
                        )
                        if rekeyed:
                            processed_events_external_uids.add(legacy_uid)
                        last_modified = None
                        if "LAST-MODIFIED" in event:
                            last_modified = self._realm_codec_registry.db_decode(
                                Timestamp, event["LAST-MODIFIED"].dt
                            )
                        description = (
                            str(event["DESCRIPTION"])
                            if "DESCRIPTION" in event
                            else None
                        )

                        total_duration = min(
                            MAX_DURATION_MINS, end_time.mins_since(start_time)
                        )

                        if uid not in all_in_day_events_by_external_uid:
                            async with (
                                self._domain_storage_engine.get_unit_of_work() as uow
                            ):
                                schedule_event_in_day = ScheduleEventInDay.new_schedule_event_in_day_from_external_ical(
                                    ctx,
                                    schedule_domain_ref_id=schedule_domain.ref_id,
                                    schedule_stream_ref_id=schedule_stream.ref_id,
                                    name=in_day_name,
                                    external_uid=uid,
                                )
                                schedule_event_in_day = (
                                    await self._create_schedule_crown_entity(
                                        ctx,
                                        uow,
                                        progress_reporter,
                                        schedule_event_in_day,
                                        user,
                                    )
                                )
                                await progress_reporter.mark_created(
                                    schedule_event_in_day
                                )
                                newly_created_schedule_in_day.add(
                                    schedule_event_in_day.ref_id
                                )

                                time_event_in_day_block = TimeEventInDayBlock.new_time_event_for_schedule_event(
                                    ctx,
                                    time_event_domain_ref_id=time_event_domain.ref_id,
                                    schedule_event_ref_id=schedule_event_in_day.ref_id,
                                    start_date=ADate.from_date(start_time.as_date()),
                                    start_time_in_day=TimeInDay.from_parts(
                                        start_time.value.hour, start_time.value.minute
                                    ),
                                    duration_mins=total_duration,
                                    buffer_before_mins=None,
                                    buffer_after_mins=None,
                                )
                                time_event_in_day_block = await uow.get_for(
                                    TimeEventInDayBlock
                                ).create(time_event_in_day_block)

                                if description is not None:
                                    note_content = [
                                        ParagraphBlock(
                                            kind="paragraph",
                                            correlation_id=CorrelationId("0"),
                                            text=description,
                                        )
                                    ]
                                    note = Note.new_note(
                                        ctx,
                                        note_collection_ref_id=note_collection.ref_id,
                                        owner=EntityLink.std(
                                            NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value,
                                            schedule_event_in_day.ref_id,
                                        ),
                                        content=note_content,
                                    )
                                    note = await uow.get_for(Note).create(note)

                                all_in_day_events.append(schedule_event_in_day)
                                all_in_day_events_by_external_uid[uid] = (
                                    schedule_event_in_day
                                )
                                all_time_event_in_day_blocks_by_source_entity_ref_id[
                                    schedule_event_in_day.ref_id
                                ] = time_event_in_day_block
                                sync_log_entry = sync_log_entry.add_entity(
                                    ctx, schedule_event_in_day
                                )
                        elif (
                            rekeyed
                            or sync_even_if_not_modified
                            or (last_modified is None)
                            or (
                                last_modified
                                > all_in_day_events_by_external_uid[
                                    uid
                                ].last_modified_time
                            )
                        ):
                            async with (
                                self._domain_storage_engine.get_unit_of_work() as uow
                            ):
                                schedule_event_in_day = (
                                    all_in_day_events_by_external_uid[uid]
                                )
                                schedule_event_in_day = schedule_event_in_day.update(
                                    ctx,
                                    name=UpdateAction.change_to(in_day_name),
                                )
                                await uow.get_for(ScheduleEventInDay).save(
                                    schedule_event_in_day
                                )
                                await progress_reporter.mark_updated(
                                    schedule_event_in_day
                                )

                                time_event_in_day_block = all_time_event_in_day_blocks_by_source_entity_ref_id[
                                    schedule_event_in_day.ref_id
                                ]
                                time_event_in_day_block = time_event_in_day_block.update(
                                    ctx,
                                    start_date=UpdateAction.change_to(
                                        ADate.from_date(start_time.as_date())
                                    ),
                                    start_time_in_day=UpdateAction.change_to(
                                        TimeInDay.from_parts(
                                            start_time.value.hour,
                                            start_time.value.minute,
                                        )
                                    ),
                                    duration_mins=UpdateAction.change_to(
                                        total_duration
                                    ),
                                    # Buffers are a local concern, so an
                                    # external re-sync leaves them alone.
                                    buffer_before_mins=UpdateAction.do_nothing(),
                                    buffer_after_mins=UpdateAction.do_nothing(),
                                )
                                await uow.get_for(TimeEventInDayBlock).save(
                                    time_event_in_day_block
                                )

                                if description is not None:
                                    note = all_notes_for_in_day_by_source_entity_ref_id.get(
                                        schedule_event_in_day.ref_id, None
                                    )
                                    if note is None:
                                        note_content = [
                                            ParagraphBlock(
                                                kind="paragraph",
                                                correlation_id=CorrelationId("0"),
                                                text=description,
                                            )
                                        ]
                                        note = Note.new_note(
                                            ctx,
                                            note_collection_ref_id=note_collection.ref_id,
                                            owner=EntityLink.std(
                                                NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value,
                                                schedule_event_in_day.ref_id,
                                            ),
                                            content=note_content,
                                        )
                                        note = await uow.get_for(Note).create(note)
                                        all_notes_for_in_day_by_source_entity_ref_id[
                                            schedule_event_in_day.ref_id
                                        ] = note
                                    else:
                                        note_content = [
                                            ParagraphBlock(
                                                kind="paragraph",
                                                correlation_id=CorrelationId("0"),
                                                text=description,
                                            )
                                        ]
                                        note = note.update(
                                            ctx,
                                            content=UpdateAction.change_to(
                                                note_content
                                            ),
                                        )
                                        await uow.get_for(Note).save(note)
                                else:
                                    note = all_notes_for_in_day_by_source_entity_ref_id.get(
                                        schedule_event_in_day.ref_id, None
                                    )
                                    if note is not None:
                                        # We don't archive right now, but just blank the content. We don't have a
                                        # good story on archival and de-archival right now.
                                        note_content = [
                                            ParagraphBlock(
                                                kind="paragraph",
                                                correlation_id=CorrelationId("0"),
                                                text="",
                                            )
                                        ]
                                        note = note.update(
                                            ctx,
                                            content=UpdateAction.change_to(
                                                note_content
                                            ),
                                        )
                                        await uow.get_for(Note).save(note)

                                if (
                                    schedule_event_in_day.ref_id
                                    not in newly_created_schedule_in_day
                                ):
                                    sync_log_entry = sync_log_entry.add_entity(
                                        ctx, schedule_event_in_day
                                    )

                        processed_events_external_uids.add(uid)

            # Step 4: Archive old events not present in the stream anymore
            async with progress_reporter.section("Archiving old events"):
                for schedule_event_full_days in all_full_days_events:
                    if (
                        schedule_event_full_days.external_uid
                        in processed_events_external_uids
                    ):
                        continue

                    time_event_full_days_block = (
                        all_time_event_full_days_blocks_by_source_entity_ref_id[
                            schedule_event_full_days.ref_id
                        ]
                    )
                    if time_event_full_days_block.start_date < start_of_window:
                        continue

                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        await generic_crown_archiver(
                            ctx,
                            uow,
                            progress_reporter,
                            ScheduleEventFullDays,
                            schedule_event_full_days.ref_id,
                            JupiterArchivalReason.SYNC,
                        )
                        sync_log_entry = sync_log_entry.add_entity(
                            ctx, schedule_event_full_days
                        )

                for schedule_event_in_day in all_in_day_events:
                    if (
                        schedule_event_in_day.external_uid
                        in processed_events_external_uids
                    ):
                        continue

                    time_event_in_day_block = (
                        all_time_event_in_day_blocks_by_source_entity_ref_id[
                            schedule_event_in_day.ref_id
                        ]
                    )
                    if time_event_in_day_block.start_date < start_of_window:
                        continue

                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        await generic_crown_archiver(
                            ctx,
                            uow,
                            progress_reporter,
                            ScheduleEventInDay,
                            schedule_event_in_day.ref_id,
                            JupiterArchivalReason.SYNC,
                        )
                        sync_log_entry = sync_log_entry.add_entity(
                            ctx, schedule_event_in_day
                        )

            # Step 5: done!

            return sync_log_entry.mark_stream_success(
                ctx, schedule_stream_ref_id=schedule_stream.ref_id
            )
        except (ValueError, RealmDecodingError) as err:
            # What the calendar holds is not ours to vouch for: whatever of it
            # cannot be read fails this stream, not the whole sync.
            return sync_log_entry.mark_stream_error(
                ctx,
                schedule_stream_ref_id=schedule_stream.ref_id,
                error_msg=f"{err}",
            )

    def _scan_calendar(self, calendar: Component) -> tuple[set[str], set[str]]:
        """The uids of the events that start on a date, and of those that recur."""
        date_start_uids: set[str] = set()
        recurring_uids: set[str] = set()
        for vevent in calendar.walk("VEVENT"):
            if "UID" not in vevent:
                continue
            the_uid = self._realm_codec_registry.db_decode(
                ScheduleExternalUid, vevent["UID"].to_ical().decode()
            ).the_uid
            if "DTSTART" in vevent and _is_a_date(vevent["DTSTART"].dt):
                date_start_uids.add(the_uid)
            if "RRULE" in vevent or "RDATE" in vevent or "RECURRENCE-ID" in vevent:
                recurring_uids.add(the_uid)
        return date_start_uids, recurring_uids

    def _external_uids(
        self,
        event: Component,
        uid_base: ScheduleExternalUid,
        start: str,
        recurring_uids: set[str],
    ) -> tuple[ScheduleExternalUid, ScheduleExternalUid]:
        """The key an event is known by, and the one it was known by before.

        An event is its UID, and an occurrence of a recurring one its UID and
        RECURRENCE-ID, the start it was first given: neither changes when the
        event moves. The keys used to hold the start too, so that a moved event
        came in as a new one, and the events stored then still have those.
        """
        key = uid_base.the_uid
        legacy_key = f"{uid_base.the_uid}:{start}"
        if "RECURRENCE-ID" in event:
            recurrence_id = self._realm_codec_registry.db_decode(
                Timestamp, event["RECURRENCE-ID"].dt
            )
            legacy_key = f"{legacy_key}:{recurrence_id}"
            if uid_base.the_uid in recurring_uids:
                key = f"{key}:{recurrence_id}"
        return (
            ScheduleExternalUid.from_string(key),
            ScheduleExternalUid.from_string(legacy_key),
        )

    async def _adopt_by_legacy_uid(
        self,
        ctx: DomainContext,
        entity_type: type[_ScheduleEventT],
        events_by_external_uid: dict[ScheduleExternalUid | None, _ScheduleEventT],
        uid: ScheduleExternalUid,
        legacy_uid: ScheduleExternalUid,
    ) -> bool:
        """Move an event stored under its old key to its key now."""
        if uid in events_by_external_uid or legacy_uid not in events_by_external_uid:
            return False
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            event = events_by_external_uid.pop(legacy_uid).rekey_external_uid(ctx, uid)
            event = await uow.get_for(entity_type).save(event)
        events_by_external_uid[uid] = event
        return True

    async def _create_schedule_crown_entity(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        entity: _CrownEntityT,
        user: User,
    ) -> _CrownEntityT:
        """Create a schedule crown entity and set up inherited access."""
        return await self._crown_entity_writer.create_entity(
            ctx,
            uow,
            progress_reporter,
            user.ref_id,
            entity,
        )

    def _retrieve_calendar_ical(self, schedule_stream: ScheduleStream) -> Component:
        """Retrieve the iCal for a schedule stream."""
        try:
            calendar_ical_response = requests.get(
                cast(URL, schedule_stream.source_ical_url).the_url, timeout=10
            )
            if calendar_ical_response.status_code != 200:
                # Early exit mark some error in sync log entry
                raise ValueError(
                    f"Failed to fetch iCal from {schedule_stream.source_ical_url} (error {calendar_ical_response.status_code})"
                )
            calendar_ical = calendar_ical_response.text
        except requests.exceptions.Timeout as err:
            raise ValueError(
                f"Failed to fetch iCal from {schedule_stream.source_ical_url} (timeout)"
            ) from err
        except requests.RequestException as err:
            # Early exit in sync log entry
            raise ValueError(
                f"Failed to fetch iCal from {schedule_stream.source_ical_url} ({err})"
            ) from err

        try:
            calendar = Calendar.from_ical(calendar_ical)
        except ValueError as err:
            # Early exit in sync log entry
            raise ValueError(
                f"Failed to parse iCal from {schedule_stream.source_ical_url} ({err})"
            ) from err

        return calendar

    def _build_processing_window(self, today: ADate) -> tuple[ADate, ADate]:
        """Build the processing window."""
        today_date = today.the_date
        start_of_window = today_date.start_of("year").add(years=-1)
        end_of_window = today_date.add(days=30).end_of("year")
        return (ADate.from_date(start_of_window), ADate.from_date(end_of_window))
