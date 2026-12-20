"""Tests for the name of a event in a day."""

import pytest
from jupiter.core.apps.schedule.sub.event_in_day.name import ScheduleEventInDayName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = ScheduleEventInDayName("Stand-up")

    assert str(name) == "Stand-up"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(ScheduleEventInDayName, " Stand-up  ") == ScheduleEventInDayName(
        "Stand-up"
    )


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(ScheduleEventInDayName, "   ")
