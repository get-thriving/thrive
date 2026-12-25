"""Tests for the id an external calendar gives an event."""

import pytest
from jupiter.core.apps.schedule.sub.external_sync_log.external_uid import (
    ScheduleExternalUid,
)
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_uid_is_stored_and_read_back() -> None:
    """As is, whatever it looks like."""
    uid = ScheduleExternalUid.from_string("abc-123@calendar.example.com:2026-06-15")

    assert uid.the_uid == "abc-123@calendar.example.com:2026-06-15"
    assert stored_and_read_back(uid) == uid


def test_a_uid_is_read_from_a_string() -> None:
    """Untouched."""
    assert read(ScheduleExternalUid, " a b ") == ScheduleExternalUid(" a b ")


def test_a_uid_is_not_empty() -> None:
    """An event without one cannot be followed."""
    with pytest.raises(InputValidationError):
        ScheduleExternalUid.from_string("")
    with pytest.raises(InputValidationError):
        read(ScheduleExternalUid, "")
