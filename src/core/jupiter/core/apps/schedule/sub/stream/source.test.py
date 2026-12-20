"""Tests for where the events of a schedule stream come from."""

import pytest
from jupiter.core.apps.schedule.sub.stream.source import ScheduleStreamSource
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.realm.realm import RealmDecodingError


@pytest.mark.parametrize("source", list(ScheduleStreamSource))
def test_every_source_is_stored_and_read_back(source: ScheduleStreamSource) -> None:
    """By its name."""
    assert stored_and_read_back(source) == source


def test_a_source_is_read_from_its_name() -> None:
    """Made by hand, or following an external calendar."""
    assert read(ScheduleStreamSource, "user") == ScheduleStreamSource.USER
    assert (
        read(ScheduleStreamSource, "external-ical")
        == ScheduleStreamSource.EXTERNAL_ICAL
    )


def test_an_unknown_source_is_refused() -> None:
    """There are two."""
    with pytest.raises(RealmDecodingError):
        read(ScheduleStreamSource, "google")
