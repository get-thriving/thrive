"""Tests for an entry of the sync log, the record of one sync."""

import pytest
from jupiter.core.apps.schedule.sub.external_sync_log.entry import (
    ScheduleExternalSyncLogEntry,
)
from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


def _entry(
    today: str = "2026-06-15",
    start: str = "2025-01-01",
    end: str = "2026-12-31",
) -> ScheduleExternalSyncLogEntry:
    return ScheduleExternalSyncLogEntry.new_log_entry(
        make_domain_context(),
        schedule_external_sync_log_ref_id=EntityId("1"),
        today=ADate.from_str(today),
        start_of_window=ADate.from_str(start),
        end_of_window=ADate.from_str(end),
        sync_even_if_not_modified=False,
        filter_schedule_stream_ref_id=None,
    )


def _stream(ref_id: int) -> ScheduleStream:
    return ScheduleStream.new_schedule_stream_for_user(
        make_domain_context(),
        schedule_domain_ref_id=EntityId("1"),
        name=ScheduleStreamName(f"Stream {ref_id}"),
        color=ScheduleStreamColor.BLUE,
    ).assign_ref_id(EntityId(str(ref_id)))


def test_a_new_entry_is_open_and_empty() -> None:
    """Named for when it was made, with the window it covers."""
    entry = _entry()

    assert entry.opened
    assert entry.per_stream_results == []
    assert entry.entity_records == []
    assert not entry.even_more_entity_records
    assert str(entry.name).startswith("Sync log entry ")
    assert entry.start_of_window == ADate.from_str("2025-01-01")


@pytest.mark.parametrize(
    ("today", "start", "end"),
    [
        ("2026-06-15", "2026-12-31", "2025-01-01"),
        ("2024-06-15", "2025-01-01", "2026-12-31"),
        ("2027-06-15", "2025-01-01", "2026-12-31"),
    ],
)
def test_today_is_within_a_window_that_runs_forward(
    today: str, start: str, end: str
) -> None:
    """Otherwise there is nothing sensible to sync."""
    with pytest.raises(InputValidationError):
        _entry(today, start, end)


def test_each_stream_is_marked_as_it_went() -> None:
    """In the order they were synced, with the error of a failed one."""
    entry = (
        _entry()
        .mark_stream_success(make_domain_context(), EntityId("2"))
        .mark_stream_error(make_domain_context(), EntityId("3"), "Timed out")
    )

    assert [
        (result.schedule_stream_ref_id, result.success, result.error_msg)
        for result in entry.per_stream_results
    ] == [(EntityId("2"), True, None), (EntityId("3"), False, "Timed out")]


def test_the_entities_it_touched_are_recorded_up_to_a_hundred() -> None:
    """Past that, only that there were more."""
    entry = _entry().add_entity(make_domain_context(), _stream(7))
    assert [(r.ref_id, str(r.name)) for r in entry.entity_records] == [
        (EntityId("7"), "Stream 7")
    ]

    for ref_id in range(8, 108):
        entry = entry.add_entity(make_domain_context(), _stream(ref_id))

    assert len(entry.entity_records) == 100
    assert entry.even_more_entity_records


def test_a_closed_entry_takes_nothing_more() -> None:
    """The sync is over."""
    entry = _entry().close(make_domain_context())

    assert not entry.opened
    with pytest.raises(Exception, match="closed sync log entry"):
        entry.mark_stream_success(make_domain_context(), EntityId("2"))
    with pytest.raises(Exception, match="closed sync log entry"):
        entry.mark_stream_error(make_domain_context(), EntityId("2"), "No")
    with pytest.raises(Exception, match="closed sync log entry"):
        entry.add_entity(make_domain_context(), _stream(2))
