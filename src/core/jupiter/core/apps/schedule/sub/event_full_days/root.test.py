"""Tests for an event of whole days of a schedule stream."""

import pytest
from jupiter.core.apps.schedule.sub.event_full_days.name import (
    ScheduleEventFullDaysName,
)
from jupiter.core.apps.schedule.sub.event_full_days.root import ScheduleEventFullDays
from jupiter.core.apps.schedule.sub.external_sync_log.external_uid import (
    ScheduleExternalUid,
)
from jupiter.core.apps.schedule.sub.stream.source import ScheduleStreamSource
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _users() -> ScheduleEventFullDays:
    return ScheduleEventFullDays.new_schedule_full_days_block_for_user(
        make_domain_context(),
        schedule_domain_ref_id=EntityId("1"),
        schedule_stream_ref_id=EntityId("2"),
        name=ScheduleEventFullDaysName("Stand-up"),
    )


def _external() -> ScheduleEventFullDays:
    return ScheduleEventFullDays.new_schedule_full_days_block_from_external_ical(
        make_domain_context(),
        schedule_domain_ref_id=EntityId("1"),
        schedule_stream_ref_id=EntityId("2"),
        name=ScheduleEventFullDaysName("Stand-up"),
        external_uid=ScheduleExternalUid("abc@example.com:2026-06-15"),
    )


def test_an_event_made_by_hand_is_the_users() -> None:
    """In its stream, with no id from outside, and free to change."""
    event = _users()

    assert event.schedule_domain.ref_id == EntityId("1")
    assert event.schedule_stream_ref_id == EntityId("2")
    assert event.source == ScheduleStreamSource.USER
    assert event.external_uid is None
    assert event.can_be_modified_independently


def test_an_event_from_a_calendar_keeps_its_id_there() -> None:
    """It is changed by syncing, not by hand."""
    event = _external()

    assert event.source == ScheduleStreamSource.EXTERNAL_ICAL
    assert event.external_uid == ScheduleExternalUid("abc@example.com:2026-06-15")
    assert not event.can_be_modified_independently


def test_an_event_moves_to_another_stream() -> None:
    """When it was made by hand."""
    moved = _users().change_schedule_stream(
        make_domain_context(), schedule_stream_ref_id=EntityId("3")
    )

    assert moved.schedule_stream_ref_id == EntityId("3")


def test_an_event_from_a_calendar_stays_in_its_stream() -> None:
    """Which follows the calendar; asking is a mistake of the asker."""
    with pytest.raises(InputValidationError):
        _external().change_schedule_stream(
            make_domain_context(), schedule_stream_ref_id=EntityId("3")
        )


def test_an_update_renames_it_or_not() -> None:
    """As told."""
    event = _users()

    renamed = event.update(
        make_domain_context(),
        name=UpdateAction.change_to(ScheduleEventFullDaysName("Retro")),
    )
    kept = event.update(make_domain_context(), name=UpdateAction.do_nothing())

    assert str(renamed.name) == "Retro"
    assert str(kept.name) == "Stand-up"


def test_an_event_from_a_calendar_is_rekeyed() -> None:
    """The sync moves it to the key it now knows it by."""
    event = _external().rekey_external_uid(
        make_domain_context(), ScheduleExternalUid("abc@example.com")
    )

    assert event.external_uid == ScheduleExternalUid("abc@example.com")
