"""Tests for the name of a schedule export."""

import pytest
from jupiter.core.apps.schedule.sub.export.name import ScheduleExportName
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_name_is_stored_and_read_back() -> None:
    """As is."""
    name = ScheduleExportName("Shared calendar")

    assert str(name) == "Shared calendar"
    assert stored_and_read_back(name) == name


def test_a_name_is_read_without_its_extra_spaces() -> None:
    """Around it and between its words."""
    assert read(ScheduleExportName, "  Shared  calendar") == ScheduleExportName(
        "Shared calendar"
    )


def test_a_name_is_not_empty() -> None:
    """Spaces alone do not make one."""
    with pytest.raises(InputValidationError):
        read(ScheduleExportName, "   ")
