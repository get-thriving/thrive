"""Tests for the service that syncs the streams that follow external calendars."""

import datetime

import pytest
import requests
from jupiter.core.apps.schedule.service.external_sync_service import (
    ScheduleExternalSyncService,
)
from jupiter.core.apps.schedule.sub.event_full_days.root import ScheduleEventFullDays
from jupiter.core.apps.schedule.sub.event_in_day.root import ScheduleEventInDay
from jupiter.core.apps.schedule.sub.external_sync_log.entry import (
    ScheduleExternalSyncLogEntry,
)
from jupiter.core.apps.schedule.sub.external_sync_log.external_uid import (
    ScheduleExternalUid,
)
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_event_in_day,
    an_external_stream,
    an_ical,
    an_ical_full_days_event,
    an_ical_in_day_event,
    event_full_days_link,
    event_in_day_link,
    events_full_days_of,
    events_in_day_of,
    full_days_block_of,
    in_day_block_of,
    load_stream,
    serve_ical,
    sync_log_entries_of,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.notes.content_block import ParagraphBlock
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.crown_entity_writer import AclCrownEntityWriter
from jupiter.core.testing.world import World, concept_registry, realm_codec_registry
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _sync(
    world: World,
    today: str = "2026-06-15",
    *,
    even_if_not_modified: bool = False,
    streams: list[ScheduleStream] | None = None,
) -> ScheduleExternalSyncLogEntry:
    async with world.uow() as uow:
        workspace = await uow.get_for(Workspace).load_by_id(world.workspace_ref_id)
        user = await uow.get_for(User).load_by_id(world.user_ref_id)
    await ScheduleExternalSyncService(
        time_provider=world.time,
        realm_codec_registry=realm_codec_registry(),
        domain_storage_engine=world.ports.domain_storage_engine,
        crown_entity_writer=AclCrownEntityWriter(concept_registry()),
    ).do_it(
        world.domain_context(),
        NoOpProgressReporter(),
        workspace,
        user,
        ADate.from_str(today),
        even_if_not_modified,
        [stream.ref_id for stream in streams] if streams is not None else None,
    )
    return (await sync_log_entries_of(world))[-1]


async def _note_text(world: World, owner: EntityLink) -> str | None:
    async with world.uow() as uow:
        note: Note | None = await uow.get(NoteRepository).load_optional_for_owner(
            owner, allow_archived=True
        )
    if note is None:
        return None
    return "".join(
        block.text for block in note.content if isinstance(block, ParagraphBlock)
    )


def _names(events: list[ScheduleEventInDay] | list[ScheduleEventFullDays]) -> list[str]:
    return [str(event.name) for event in events if not event.archived]


async def test_the_events_of_a_calendar_come_in_with_their_blocks_and_notes(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Whole days and times in a day, each as its own kind, the stream renamed."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_in_day_event("a@x", "Stand-up", description="Bring coffee"),
            an_ical_full_days_event("b@x", "Offsite"),
        ),
    )

    entry = await _sync(world)

    assert str((await load_stream(world, stream)).name) == "Team"
    (stand_up,) = await events_in_day_of(world, stream)
    (offsite,) = await events_full_days_of(world, stream)
    assert str(stand_up.name) == "Stand-up"
    assert stand_up.external_uid is not None
    assert stand_up.external_uid.the_uid == "a@x"
    in_day_block = await in_day_block_of(world, stand_up)
    assert str(in_day_block.start_date) == "2026-06-15"
    assert str(in_day_block.start_time_in_day) == "09:00"
    assert in_day_block.duration_mins == 60
    full_days_block = await full_days_block_of(world, offsite)
    assert str(full_days_block.start_date) == "2026-06-15"
    assert full_days_block.duration_days == 2
    assert await _note_text(world, event_in_day_link(stand_up)) == "Bring coffee"
    assert await _note_text(world, event_full_days_link(offsite)) is None
    assert not entry.opened
    (result,) = entry.per_stream_results
    assert result.schedule_stream_ref_id == stream.ref_id
    assert result.success
    assert {record.ref_id for record in entry.entity_records} >= {
        stream.ref_id,
        stand_up.ref_id,
        offsite.ref_id,
    }


async def test_a_sync_again_changes_events_without_a_last_modified_time(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """There is no telling whether they changed, so they are taken as they are."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(
        monkeypatch,
        an_ical("Team", an_ical_full_days_event("b@x", "Offsite", end="20260618")),
    )
    await _sync(world)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_full_days_event(
                "b@x", "Offsite in Lisbon", end="20260619", description="Flights"
            ),
        ),
    )

    await _sync(world)

    (offsite,) = await events_full_days_of(world, stream)
    assert str(offsite.name) == "Offsite in Lisbon"
    assert (await full_days_block_of(world, offsite)).duration_days == 4
    assert await _note_text(world, event_full_days_link(offsite)) == "Flights"


async def test_an_event_last_modified_before_the_last_sync_is_left_alone(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unless asked to sync everything, or it changed since."""
    stream = await an_external_stream(world, monkeypatch)

    def _serve(name: str, last_modified: str) -> None:
        serve_ical(
            monkeypatch,
            an_ical(
                "Team",
                an_ical_in_day_event("a@x", name, last_modified=last_modified),
            ),
        )

    _serve("Stand-up", "20260101T000000Z")
    await _sync(world)

    _serve("Daily", "20260101T000000Z")
    await _sync(world)
    assert _names(await events_in_day_of(world, stream)) == ["Stand-up"]

    await _sync(world, even_if_not_modified=True)
    assert _names(await events_in_day_of(world, stream)) == ["Daily"]

    _serve("Daily sync", "20270101T000000Z")
    await _sync(world)
    assert _names(await events_in_day_of(world, stream)) == ["Daily sync"]


async def test_a_description_that_goes_away_blanks_the_note(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The note stays, empty."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_in_day_event("a@x", "Stand-up", description="Bring coffee"),
            an_ical_full_days_event("b@x", "Offsite", description="Pack"),
        ),
    )
    await _sync(world)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_in_day_event("a@x", "Stand-up"),
            an_ical_full_days_event("b@x", "Offsite"),
        ),
    )

    await _sync(world)

    (stand_up,) = await events_in_day_of(world, stream)
    (offsite,) = await events_full_days_of(world, stream)
    assert await _note_text(world, event_in_day_link(stand_up)) == ""
    assert await _note_text(world, event_full_days_link(offsite)) == ""


async def test_a_moved_event_in_a_day_is_the_same_event_moved(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its UID is what it is known by, not its start."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(monkeypatch, an_ical("Team", an_ical_in_day_event("a@x", "Stand-up")))
    await _sync(world)
    (before,) = await events_in_day_of(world, stream)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_in_day_event(
                "a@x", "Stand-up", "20260616T090000Z", "20260616T093000Z"
            ),
        ),
    )

    await _sync(world)

    (after,) = await events_in_day_of(world, stream)
    assert after.ref_id == before.ref_id
    assert not after.archived
    block = await in_day_block_of(world, after)
    assert str(block.start_date) == "2026-06-16"
    assert block.duration_mins == 30


async def test_a_moved_occurrence_of_a_recurring_event_is_the_same_one_moved(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An occurrence is known by the start it was first given."""
    stream = await an_external_stream(world, monkeypatch)
    weekly = an_ical_in_day_event("a@x", "Stand-up").replace(
        "END:VEVENT", "RRULE:FREQ=WEEKLY;COUNT=3\r\nEND:VEVENT"
    )
    serve_ical(monkeypatch, an_ical("Team", weekly))
    await _sync(world)
    before = {
        str((await in_day_block_of(world, e)).start_date): e.ref_id
        for e in await events_in_day_of(world, stream)
    }
    moved = an_ical_in_day_event(
        "a@x", "Stand-up", "20260623T120000Z", "20260623T130000Z"
    ).replace("END:VEVENT", "RECURRENCE-ID:20260622T090000Z\r\nEND:VEVENT")
    serve_ical(monkeypatch, an_ical("Team", weekly, moved))

    await _sync(world)

    after = {
        str((await in_day_block_of(world, e)).start_date): e.ref_id
        for e in await events_in_day_of(world, stream)
        if not e.archived
    }
    assert after == {
        "2026-06-15": before["2026-06-15"],
        "2026-06-23": before["2026-06-22"],
        "2026-06-29": before["2026-06-29"],
    }


async def test_an_event_kept_under_its_old_key_is_taken_over(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The keys held the start once: such an event is kept, under its key now.

    Its old key is had again only while it has not moved, so the first sync
    takes it over before it can, and it moves as any other after that.
    """
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(monkeypatch, an_ical("Team", an_ical_in_day_event("a@x", "Stand-up")))
    await _sync(world)
    (event,) = await events_in_day_of(world, stream)
    start = realm_codec_registry().db_decode(
        Timestamp, datetime.datetime(2026, 6, 15, 9, tzinfo=datetime.UTC)
    )
    async with world.uow() as uow:
        await uow.get_for(ScheduleEventInDay).save(
            event.rekey_external_uid(
                world.domain_context(),
                ScheduleExternalUid.from_string(f"a@x:{start}:{start}"),
            )
        )

    await _sync(world)

    (kept,) = await events_in_day_of(world, stream)
    assert kept.ref_id == event.ref_id
    assert not kept.archived
    assert kept.external_uid == ScheduleExternalUid.from_string("a@x")
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_in_day_event(
                "a@x", "Stand-up", "20260616T090000Z", "20260616T093000Z"
            ),
        ),
    )
    await _sync(world)
    (moved,) = await events_in_day_of(world, stream)
    assert moved.ref_id == event.ref_id
    assert str((await in_day_block_of(world, moved)).start_date) == "2026-06-16"


async def test_events_gone_from_the_calendar_are_archived_within_the_window(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Those from before the window are history, and stay."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_full_days_event("old@x", "Old offsite", "20250301", "20250302"),
            an_ical_full_days_event("new@x", "Offsite"),
            an_ical_in_day_event("a@x", "Stand-up"),
            an_ical_in_day_event(
                "old-a@x", "Old stand-up", "20250301T090000Z", "20250301T100000Z"
            ),
        ),
    )
    await _sync(world)
    serve_ical(monkeypatch, an_ical("Team"))

    await _sync(world, "2027-06-15")

    new, old = await events_full_days_of(world, stream)
    old_stand_up, stand_up = sorted(
        await events_in_day_of(world, stream), key=lambda e: str(e.name)
    )
    assert str(old.name) == "Old offsite"
    assert not old.archived
    assert new.archived
    assert new.get_archival_reason(JupiterArchivalReason) == JupiterArchivalReason.SYNC
    assert stand_up.archived
    assert str(old_stand_up.name) == "Old stand-up"
    assert not old_stand_up.archived


async def test_only_events_in_the_window_come_in(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """From the start of last year to the end of the year a month from now."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_full_days_event("a@x", "Too old", "20241230", "20241231"),
            an_ical_full_days_event("b@x", "First", "20250101", "20250102"),
            an_ical_full_days_event("c@x", "Last", "20261230", "20261231"),
            an_ical_full_days_event("d@x", "Too late", "20270102", "20270103"),
        ),
    )

    entry = await _sync(world)

    assert str(entry.start_of_window) == "2025-01-01"
    assert str(entry.end_of_window) == "2026-12-31"
    assert _names(await events_full_days_of(world, stream)) == ["First", "Last"]


async def test_a_recurring_event_comes_in_once_per_occurrence(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each on its day."""
    stream = await an_external_stream(world, monkeypatch)
    weekly = an_ical_in_day_event("a@x", "Stand-up").replace(
        "END:VEVENT", "RRULE:FREQ=WEEKLY;COUNT=3\r\nEND:VEVENT"
    )
    serve_ical(monkeypatch, an_ical("Team", weekly))

    await _sync(world)

    events = await events_in_day_of(world, stream)
    starts = sorted([str((await in_day_block_of(world, e)).start_date) for e in events])
    assert starts == ["2026-06-15", "2026-06-22", "2026-06-29"]


async def test_a_malformed_event_is_skipped(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One without a summary, say, and the rest still come in."""
    stream = await an_external_stream(world, monkeypatch)
    nameless = an_ical_in_day_event("a@x", "Nameless").replace(
        "SUMMARY:Nameless\r\n", ""
    )
    serve_ical(
        monkeypatch, an_ical("Team", nameless, an_ical_in_day_event("b@x", "Retro"))
    )

    entry = await _sync(world)

    assert _names(await events_in_day_of(world, stream)) == ["Retro"]
    assert entry.per_stream_results[0].success


@pytest.mark.parametrize(
    ("start", "end", "days"),
    [
        # A date start, as the calendar writes it, and the end at a time.
        ("DTSTART;VALUE=DATE:20260615", "DTEND:20260615T100000Z", 1),
        ("DTSTART;VALUE=DATE:20260615", "DTEND:20260617T000000Z", 2),
        # A bare date, with no VALUE=DATE.
        ("DTSTART:20260615", "DTEND:20260617", 2),
    ],
)
async def test_an_event_that_starts_on_a_date_is_of_whole_days(
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    start: str,
    end: str,
    days: int,
) -> None:
    """However it ends: up to the day of its end, that day in if at a time."""
    stream = await an_external_stream(world, monkeypatch)
    odd = "\r\n".join(
        ["BEGIN:VEVENT", "UID:a@x", "SUMMARY:Odd", start, end, "END:VEVENT"]
    )
    serve_ical(monkeypatch, an_ical("Team", odd))

    entry = await _sync(world)

    assert entry.per_stream_results[0].success
    assert await events_in_day_of(world, stream) == []
    (event,) = await events_full_days_of(world, stream)
    block = await full_days_block_of(world, event)
    assert str(block.start_date) == "2026-06-15"
    assert block.duration_days == days


@pytest.mark.parametrize(
    ("status_code", "fails_with", "message"),
    [
        (500, None, "error 500"),
        (200, requests.exceptions.Timeout(), "timeout"),
        (200, requests.exceptions.ConnectionError("refused"), "refused"),
    ],
)
async def test_a_calendar_that_cannot_be_fetched_fails_its_stream(
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    status_code: int,
    fails_with: Exception | None,
    message: str,
) -> None:
    """What was synced before stays, and the log says why."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(monkeypatch, an_ical("Team", an_ical_in_day_event("a@x", "Stand-up")))
    await _sync(world)
    serve_ical(monkeypatch, status_code=status_code, fails_with=fails_with)

    entry = await _sync(world)

    (result,) = entry.per_stream_results
    assert not result.success
    assert result.error_msg is not None
    assert "Failed to fetch iCal" in result.error_msg
    assert message in result.error_msg
    assert _names(await events_in_day_of(world, stream)) == ["Stand-up"]
    assert not entry.opened


async def test_a_calendar_that_cannot_be_read_fails_its_stream(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Whatever the server sends, it has to be iCal."""
    await an_external_stream(world, monkeypatch)
    serve_ical(monkeypatch, "<html>Not a calendar</html>")

    entry = await _sync(world)

    (result,) = entry.per_stream_results
    assert not result.success
    assert result.error_msg is not None
    assert "Failed to parse iCal" in result.error_msg


async def test_one_failing_calendar_does_not_stop_the_others(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each stream is synced on its own."""
    first = await an_external_stream(world, monkeypatch)
    second = await an_external_stream(world, monkeypatch)
    calls: list[str] = []

    class _Response:
        def __init__(self, status_code: int, text: str) -> None:
            self.status_code = status_code
            self.text = text

    def _get(url: str, timeout: int) -> _Response:
        calls.append(url)
        if len(calls) == 1:
            return _Response(500, "")
        return _Response(200, an_ical("Team", an_ical_in_day_event("a@x", "Stand-up")))

    monkeypatch.setattr(requests, "get", _get)

    entry = await _sync(world)

    assert [result.success for result in entry.per_stream_results] == [False, True]
    assert await events_in_day_of(world, first) == []
    assert _names(await events_in_day_of(world, second)) == ["Stand-up"]


async def test_only_the_streams_asked_for_are_synced(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """And never those made by hand."""
    first = await an_external_stream(world, monkeypatch)
    second = await an_external_stream(world, monkeypatch)
    by_hand = await a_stream(world)
    await an_event_in_day(world, by_hand, "Dentist")
    served = serve_ical(
        monkeypatch, an_ical("Team", an_ical_in_day_event("a@x", "Stand-up"))
    )

    entry = await _sync(world, streams=[second, by_hand])

    assert len(served.asked_for) == 1
    assert [result.schedule_stream_ref_id for result in entry.per_stream_results] == [
        second.ref_id
    ]
    assert entry.filter_schedule_stream_ref_id == [second.ref_id, by_hand.ref_id]
    assert await events_in_day_of(world, first) == []
    assert _names(await events_in_day_of(world, by_hand)) == ["Dentist"]


async def test_archived_streams_are_not_synced(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Their calendar is not even fetched."""
    stream = await an_external_stream(world, monkeypatch)
    async with world.uow() as uow:
        await uow.get_for(ScheduleStream).save(
            stream.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )
    served = serve_ical(monkeypatch)

    entry = await _sync(world)

    assert served.asked_for == []
    assert entry.per_stream_results == []


async def test_a_calendar_without_a_name_keeps_its_streams_name(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The name is a common extension, not a must, and the events still come in."""
    stream = await an_external_stream(world, monkeypatch, an_ical("Team"))
    serve_ical(
        monkeypatch,
        an_ical("Team", an_ical_in_day_event("a@x", "Stand-up")).replace(
            "X-WR-CALNAME:Team\r\n", ""
        ),
    )

    entry = await _sync(world)

    assert entry.per_stream_results[0].success
    assert not entry.opened
    assert str((await load_stream(world, stream)).name) == "Team"
    assert _names(await events_in_day_of(world, stream)) == ["Stand-up"]


async def test_an_event_without_a_title_is_skipped(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Busy blocks often have none, and the rest of the calendar still comes in."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_in_day_event("a@x", " "),
            an_ical_full_days_event("b@x", ""),
            an_ical_in_day_event("c@x", "Retro"),
        ),
    )

    entry = await _sync(world)

    assert entry.per_stream_results[0].success
    assert _names(await events_in_day_of(world, stream)) == ["Retro"]
    assert await events_full_days_of(world, stream) == []


async def test_a_description_added_or_changed_later_is_the_note(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Made when it first comes, changed after; whole days and times alike."""
    stream = await an_external_stream(world, monkeypatch)

    def _serve(description: str | None) -> None:
        serve_ical(
            monkeypatch,
            an_ical(
                "Team",
                an_ical_in_day_event("a@x", "Stand-up", description=description),
                an_ical_full_days_event("b@x", "Offsite", description=description),
            ),
        )

    _serve(None)
    await _sync(world)
    _serve(None)
    await _sync(world)
    (stand_up,) = await events_in_day_of(world, stream)
    (offsite,) = await events_full_days_of(world, stream)
    assert await _note_text(world, event_in_day_link(stand_up)) is None
    assert await _note_text(world, event_full_days_link(offsite)) is None

    _serve("Bring coffee")
    await _sync(world)
    assert await _note_text(world, event_in_day_link(stand_up)) == "Bring coffee"
    assert await _note_text(world, event_full_days_link(offsite)) == "Bring coffee"

    _serve("Bring tea")
    await _sync(world)
    assert await _note_text(world, event_in_day_link(stand_up)) == "Bring tea"
    assert await _note_text(world, event_full_days_link(offsite)) == "Bring tea"


async def test_whole_days_last_modified_before_the_last_sync_are_left_alone(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """As events in a day are."""
    stream = await an_external_stream(world, monkeypatch)

    def _serve(name: str) -> None:
        serve_ical(
            monkeypatch,
            an_ical(
                "Team",
                an_ical_full_days_event("b@x", name, last_modified="20260101T000000Z"),
            ),
        )

    _serve("Offsite")
    await _sync(world)
    _serve("Offsite in Lisbon")
    await _sync(world)

    assert _names(await events_full_days_of(world, stream)) == ["Offsite"]


async def test_whole_days_kept_under_their_old_key_are_taken_over(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Their old key held the first day, and the start of the occurrence."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(monkeypatch, an_ical("Team", an_ical_full_days_event("b@x", "Offsite")))
    await _sync(world)
    (event,) = await events_full_days_of(world, stream)
    async with world.uow() as uow:
        await uow.get_for(ScheduleEventFullDays).save(
            event.rekey_external_uid(
                world.domain_context(),
                ScheduleExternalUid.from_string("b@x:2026-06-15:2026-06-15 00:00:00"),
            )
        )

    await _sync(world)

    (kept,) = await events_full_days_of(world, stream)
    assert kept.ref_id == event.ref_id
    assert not kept.archived
    assert kept.external_uid == ScheduleExternalUid.from_string("b@x")


async def test_an_event_without_a_uid_is_skipped(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """There is nothing to know it by."""
    stream = await an_external_stream(world, monkeypatch)
    uidless = an_ical_in_day_event("a@x", "Stand-up").replace("UID:a@x\r\n", "")
    serve_ical(
        monkeypatch, an_ical("Team", uidless, an_ical_in_day_event("b@x", "Retro"))
    )

    await _sync(world)

    assert _names(await events_in_day_of(world, stream)) == ["Retro"]
