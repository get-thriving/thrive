"""Tests for the name of a event of whole days."""

import pytest
from jupiter.core.apps.schedule.sub.event_full_days.name import (
    ScheduleEventFullDaysName,
)
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = ScheduleEventFullDaysName("Summer conference")

    assert str(name) == "Summer conference"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(
        ScheduleEventFullDaysName, " Summer   conference "
    ) == ScheduleEventFullDaysName("Summer conference")


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(ScheduleEventFullDaysName, "   ")
