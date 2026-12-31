"""Tests for the name of a schedule stream."""

import pytest
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = ScheduleStreamName("Team calendar")

    assert str(name) == "Team calendar"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(ScheduleStreamName, " Team   calendar ") == ScheduleStreamName(
        "Team calendar"
    )


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(ScheduleStreamName, "   ")
